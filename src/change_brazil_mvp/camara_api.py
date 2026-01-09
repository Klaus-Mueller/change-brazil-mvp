from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Optional, Tuple

import httpx
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from time import perf_counter


@dataclass(frozen=True)
class ApiSource:
    """
    Structured, citeable source descriptor (endpoint + params) to embed in outputs.
    """

    base_url: str
    path: str
    params: Dict[str, Any]

    def url(self) -> str:
        # NOTE: We keep this simple and deterministic; callers can display base_url + path + params.
        return f"{self.base_url}{self.path}"


class CamaraApiError(RuntimeError):
    pass


@dataclass
class CamaraApiStats:
    request_count: int = 0
    total_request_seconds: float = 0.0
    total_response_bytes: int = 0
    by_endpoint: Dict[str, Tuple[int, float, int]] = field(default_factory=dict)
    # Iteration stats (best-effort; only used by iterators)
    despesas_page_requests: int = 0
    eventos_page_requests: int = 0

    def add_request(self, endpoint_key: str, seconds: float, response_bytes: int) -> None:
        self.request_count += 1
        self.total_request_seconds += seconds
        self.total_response_bytes += response_bytes
        c, t, b = self.by_endpoint.get(endpoint_key, (0, 0.0, 0))
        self.by_endpoint[endpoint_key] = (c + 1, t + seconds, b + response_bytes)


class CamaraApiClient:
    """
    Official scope (MVP): ONLY these endpoints:
      - GET /deputados
      - GET /deputados/{id}
      - GET /deputados/{id}/despesas
      - GET /deputados/{id}/eventos
      - GET /eventos/{id}
    """

    def __init__(self, base_url: str, timeout_s: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.stats = CamaraApiStats()
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout_s),
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        self._client.close()

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # IMPORTANT: httpx base_url has a path component (e.g. ".../api/v2").
        # If `path` starts with "/", httpx treats it as absolute-path and may drop "/api/v2".
        # So we always send a relative path here.
        path = path.lstrip("/")
        try:
            t0 = perf_counter()
            resp = self._client.get(path, params=params or {})
            dt = perf_counter() - t0
            response_bytes = 0
            try:
                response_bytes = len(resp.content or b"")
            except Exception:
                response_bytes = 0
            self.stats.add_request(_endpoint_key(path), dt, response_bytes)
        except httpx.HTTPError as e:
            raise CamaraApiError(f"HTTP error calling {path}: {e}") from e

        if resp.status_code >= 400:
            raise CamaraApiError(
                f"HTTP {resp.status_code} calling {path} ({resp.request.url}): {resp.text[:500]}"
            )

        data = resp.json()
        if not isinstance(data, dict) or "dados" not in data:
            raise CamaraApiError(f"Unexpected response shape calling {path}")
        return data

    def iter_deputados(self, nome: Optional[str] = None) -> Iterable[Dict[str, Any]]:
        """
        Iterates deputies from GET /deputados with pagination via 'links' (rel=next).
        """
        params: Dict[str, Any] = {}
        if nome:
            params["nome"] = nome

        path = "/deputados"
        while True:
            payload = self._get(path, params=params)
            dados = payload.get("dados") or []
            if not isinstance(dados, list):
                raise CamaraApiError("Unexpected /deputados 'dados' type")
            for row in dados:
                if isinstance(row, dict):
                    yield row

            next_url = _find_next_url(payload)
            if not next_url:
                break
            path, params = _split_next_url(self.base_url, next_url)

    def get_deputado(self, deputado_id: int) -> Dict[str, Any]:
        return self._get(f"/deputados/{deputado_id}")

    def iter_despesas(
        self,
        deputado_id: int,
        ano: int = 0,
        mes: Optional[int] = None,
    ) -> Iterable[Dict[str, Any]]:
        """
        Iterates expenses from GET /deputados/{id}/despesas with pagination.

        MVP rule: `ano` is mandatory (ingestion runs year-by-year).

        Pagination strategy (robust): follow the API-provided link anchors (`self/next/first/last`)
        to traverse pages deterministically, instead of computing `pagina` ourselves.

        We also request a stable ordering to make link traversal deterministic:
          ordem=ASC&ordenarPor=ano
        """
        if not ano:
            raise ValueError("ano is mandatory for iter_despesas()")

        base_params: Dict[str, Any] = {"ano": int(ano), "ordem": "ASC", "ordenarPor": "ano"}
        if mes is not None:
            base_params["mes"] = mes

        path = f"/deputados/{deputado_id}/despesas"
        # First request (to get anchor links). We keep ordering stable and require `ano`.
        payload = self._get(path, params=base_params)
        self.stats.despesas_page_requests += 1

        # Yield the first page we already fetched (avoid double-fetching page 1).
        dados0 = payload.get("dados") or []
        if not isinstance(dados0, list):
            raise CamaraApiError("Unexpected /despesas 'dados' type")
        for row in dados0:
            if isinstance(row, dict):
                yield row

        # Walk next -> ... -> last using link anchors.
        next_href: Optional[str] = _find_link(payload, "next")
        last_href: Optional[str] = _find_link(payload, "last")
        last_page: Optional[int] = _extract_query_int(last_href, "pagina") if last_href else None
        while next_href:
            # Hard guard: never request beyond the current known last_page.
            cur_page_hint = _extract_query_int(next_href, "pagina")
            if last_page is not None and cur_page_hint is not None and cur_page_hint > last_page:
                break

            page_path, page_params = _split_next_url(self.base_url, next_href)
            # Ensure ordering and mandatory `ano` are present even if the link omits them.
            page_params.setdefault("ano", int(ano))
            page_params.setdefault("ordem", "ASC")
            page_params.setdefault("ordenarPor", "ano")

            self.stats.despesas_page_requests += 1
            try:
                page_payload = self._get(page_path, params=page_params)
            except CamaraApiError as e:
                # If the API returned a broken page but we are not at the end yet,
                # skip it and jump to the next page number until we reach `last_href`.
                cur_page = _extract_query_int(next_href, "pagina") or (
                    int(page_params["pagina"]) if isinstance(page_params.get("pagina"), int) else None
                )
                # Case 1: broken intermediate page -> jump to next page number.
                if (
                    _is_http_400(e)
                    and _is_pagination_params_error(e)
                    and last_page is not None
                    and cur_page is not None
                    and cur_page < last_page
                ):
                    # Never skip past the known last_page.
                    if cur_page + 1 > last_page:
                        break
                    next_href = _set_query_int(next_href, "pagina", cur_page + 1)
                    continue
                # Case 2: last page rejects `itens` (e.g. 15 requested but only 14 exist).
                if (
                    _is_http_400(e)
                    and _is_pagination_params_error(e)
                    and last_page is not None
                    and cur_page is not None
                    and cur_page == last_page
                ):
                    cur_itens = _extract_query_int(next_href, "itens")
                    if cur_itens is None:
                        # Nothing to tune; treat as end-of-pagination for safety.
                        break
                    # Decrease itens only for the last page until API accepts it.
                    page_payload = None
                    for new_itens in range(cur_itens - 1, 0, -1):
                        tuned_href = _set_query_int(next_href, "itens", new_itens)
                        tuned_path, tuned_params = _split_next_url(self.base_url, tuned_href)
                        tuned_params.setdefault("ano", int(ano))
                        tuned_params.setdefault("ordem", "ASC")
                        tuned_params.setdefault("ordenarPor", "ano")
                        self.stats.despesas_page_requests += 1
                        try:
                            page_payload = self._get(tuned_path, params=tuned_params)
                            next_href = tuned_href
                            break
                        except CamaraApiError as e2:
                            if _is_http_400(e2) and _is_pagination_params_error(e2):
                                continue
                            raise
                    if page_payload is None:
                        # Even `itens=1` failed; treat as end-of-pagination for safety.
                        break
                else:
                    raise

            dados = page_payload.get("dados") or []
            if not isinstance(dados, list):
                raise CamaraApiError("Unexpected /despesas 'dados' type")

            # Update last page anchor conservatively: never allow last_page to increase.
            candidate_last = _find_link(page_payload, "last")
            candidate_last_page = _extract_query_int(candidate_last, "pagina") if candidate_last else None
            if candidate_last_page is not None and (last_page is None or candidate_last_page < last_page):
                last_href = candidate_last
                last_page = candidate_last_page

            for row in dados:
                if isinstance(row, dict):
                    yield row

            # Stop if we're at last, or if there is no next.
            if last_href and next_href == last_href:
                break
            next_href = _find_link(page_payload, "next")

    def get_evento(self, evento_id: int) -> Dict[str, Any]:
        return self._get(f"/eventos/{evento_id}")

    def iter_eventos(self, deputado_id: int, ano: int = 0) -> Iterable[Dict[str, Any]]:
        """
        Iterates events (agenda) from GET /deputados/{id}/eventos with pagination via 'links' (rel=next).

        MVP rule: `ano` is mandatory (we ingest year-by-year so we can join with expenses by month).

        Preferred server-side filtering uses date range params (if accepted by the API):
          dataInicio=YYYY-01-01&dataFim=YYYY-12-31

        If the API rejects params (HTTP 400), we fall back to no filters and let downstream parsing
        drop events outside the requested year.
        """
        if not ano:
            raise ValueError("ano is mandatory for iter_eventos()")

        path = f"/deputados/{deputado_id}/eventos"
        params: Dict[str, Any] = {"dataInicio": f"{int(ano)}-01-01", "dataFim": f"{int(ano)}-12-31"}

        try:
            payload = self._get(path, params=params)
            self.stats.eventos_page_requests += 1
        except CamaraApiError as e:
            if _is_http_400(e) and _is_invalid_params_error(e):
                params = {}
                payload = self._get(path, params=params)
                self.stats.eventos_page_requests += 1
            else:
                raise

        while True:
            dados = payload.get("dados") or []
            if not isinstance(dados, list):
                raise CamaraApiError("Unexpected /eventos 'dados' type")
            for row in dados:
                if isinstance(row, dict):
                    yield row

            next_url = _find_link(payload, "next")
            if not next_url:
                break
            path, params = _split_next_url(self.base_url, next_url)
            # Ensure year filtering is preserved even if the next link omits it.
            if ano:
                params.setdefault("dataInicio", f"{int(ano)}-01-01")
                params.setdefault("dataFim", f"{int(ano)}-12-31")
            payload = self._get(path, params=params)
            self.stats.eventos_page_requests += 1


def _find_next_url(payload: Dict[str, Any]) -> Optional[str]:
    return _find_link(payload, "next")


def _find_link(payload: Dict[str, Any], rel: str) -> Optional[str]:
    links = payload.get("links") or []
    if not isinstance(links, list):
        return None
    for link in links:
        if not isinstance(link, dict):
            continue
        if link.get("rel") == rel:
            href = link.get("href")
            return href if isinstance(href, str) else None
    return None


def _split_next_url(base_url: str, href: str) -> tuple[str, Dict[str, Any]]:
    """
    The API returns absolute URLs. We convert them back to (path, params).
    """
    # Example absolute href:
    #   https://dadosabertos.camara.leg.br/api/v2/deputados?pagina=2&itens=15
    # We parse robustly and normalize numeric params to ints (API can be strict).
    parsed = urlparse(href)
    path = parsed.path

    # If the API returned a relative URL (rare), urlparse would put it in `path` anyway.
    # Ensure we return a path relative to base_url.
    if path.startswith("/api/v2"):
        path = path[len("/api/v2") :]
    path = path.lstrip("/")

    params: Dict[str, Any] = {}
    for k, v in parse_qsl(parsed.query, keep_blank_values=True):
        vv: Any = v
        if v.isdigit():
            vv = int(v)
        params[k] = vv

    return path, params


def _is_http_400(e: Exception) -> bool:
    # We only have the rendered error message from CamaraApiError; keep detection simple.
    return "HTTP 400" in str(e)


def _is_pagination_params_error(e: Exception) -> bool:
    """
    Best-effort detection for the Câmara API pagination error which includes:
      instance: "pagina, itens, ..."
    """
    msg = str(e)
    if "HTTP 400" not in msg:
        return False
    return ("pagina" in msg) and ("itens" in msg)


def _is_invalid_params_error(e: Exception) -> bool:
    """
    Best-effort detection for invalid params errors. The API often returns:
      "Parâmetro(s) inválido(s)"
    """
    msg = str(e).lower()
    return ("parâmetro" in msg or "parametro" in msg) and ("inválido" in msg or "invalido" in msg)


def _extract_query_int(href: str, key: str) -> Optional[int]:
    try:
        parsed = urlparse(href)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True):
            if k == key and v.isdigit():
                return int(v)
    except Exception:
        return None
    return None


def _set_query_int(href: str, key: str, value: int) -> str:
    """
    Returns a new href with `key` set to the given int `value` (adds key if missing).
    """
    parsed = urlparse(href)
    q = []
    seen = False
    for k, v in parse_qsl(parsed.query, keep_blank_values=True):
        if k == key:
            q.append((k, str(int(value))))
            seen = True
        else:
            q.append((k, v))
    if not seen:
        q.append((key, str(int(value))))
    return urlunparse(parsed._replace(query=urlencode(q)))


def _endpoint_key(path: str) -> str:
    # path is relative, e.g. "deputados/74398/despesas" or "deputados"
    p = path.lstrip("/")
    parts = [x for x in p.split("/") if x]
    if not parts:
        return "unknown"
    if parts[0] != "deputados":
        if parts[0] == "eventos":
            return "GET /eventos/{id}" if len(parts) >= 2 else "GET /eventos"
        return parts[0]
    if len(parts) == 1:
        return "GET /deputados"
    if len(parts) == 2:
        return "GET /deputados/{id}"
    if len(parts) >= 3 and parts[2] == "despesas":
        return "GET /deputados/{id}/despesas"
    if len(parts) >= 3 and parts[2] == "eventos":
        return "GET /deputados/{id}/eventos"
    return "deputados/other"