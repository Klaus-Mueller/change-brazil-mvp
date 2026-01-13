from __future__ import annotations

import json
import logging
import secrets
from pathlib import Path
from time import perf_counter
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from .analysis import AnalysisSource, build_report
from .camara_api import CamaraApiClient
from .neo4j_store import Neo4jConfig, Neo4jStore
from .queries import (
    by_supplier_for_deputy,
    by_type_for_deputy,
    concentration_top_n_for_deputy,
    expenses_for_supplier,
    expenses_for_deputy_by_type,
    fetch_supplier_profile,
    fetch_deputy_profile,
    overview_totals,
    recurring_suppliers_for_deputy,
    totals_for_supplier,
    totals_for_deputy_by_type,
    top_deputies_by_total,
    top_suppliers_global,
    totals_for_deputy,
)
from .settings import load_settings
from .transform import parse_deputy_from_detail, parse_event, parse_expense


logger = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)


def require_ingest_key(
    x_ingest_key: Optional[str] = Header(default=None, alias="X-Ingest-Key"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
) -> None:
    """
    Protects ingestion endpoints with an admin API key.

    Configure via env var: INGEST_API_KEY
    Provide via:
      - X-Ingest-Key: <key>
      - Authorization: Bearer <key>
    """
    s = load_settings()
    expected = (s.ingest_api_key or "").strip()
    if not expected:
        # Fail closed to avoid accidentally exposing ingestion publicly.
        raise HTTPException(status_code=500, detail="INGEST_API_KEY is not configured on the server.")

    provided = (x_ingest_key or "").strip()
    if not provided and authorization:
        parts = authorization.strip().split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            provided = parts[1].strip()

    if not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Unauthorized.")

app = FastAPI(
    title="change-brazil-mvp",
    version="0.1.0",
    description="Backend API for ingestion + explainable spending indicators (Neo4j).",
)


def _default_last_full_year() -> int:
    # Default to the last complete year (avoid partial current-year data).
    return datetime.now(timezone.utc).year - 1


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/overview")
def overview(
    ano: Optional[int] = Query(None, ge=1900, le=2100, description="Year filter (default: last full year)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Month filter (optional)"),
    uf: Optional[str] = Query(None, min_length=2, max_length=2, description="UF filter (optional)"),
    limit: int = Query(10, ge=1, le=50, description="Top list size"),
    min_total_low: float = Query(1.0, ge=0, description="Minimum total to include in 'menos gastadores' list"),
) -> Dict[str, Any]:
    """
    Global dashboard for the selected period:
    - total spent
    - top spenders / low spenders
    - top suppliers
    """
    if ano is None:
        ano = _default_last_full_year()
    if uf is not None:
        uf = uf.strip().upper() or None
    s = load_settings()
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    try:
        driver = store._driver  # internal, OK for MVP
        totals = overview_totals(driver, ano, mes, uf=uf)
        top_spenders = top_deputies_by_total(driver, ano, mes, uf=uf, limit=limit, ascending=False, min_total=0.0)
        low_spenders = top_deputies_by_total(driver, ano, mes, uf=uf, limit=limit, ascending=True, min_total=min_total_low)
        suppliers = top_suppliers_global(driver, ano, mes, uf=uf, limit=limit)
        return {
            "period": {"ano": ano, "mes": mes, "uf": uf},
            "totals": totals,
            "top_spenders": top_spenders,
            "low_spenders": low_spenders,
            "top_suppliers": suppliers,
        }
    finally:
        store.close()


def _format_brl(value: float) -> str:
    """
    Format number as Brazilian Real with pt-BR separators (no locale dependency).
    """
    s = f"{float(value):,.2f}"  # 208,630,779.26
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


@app.get("/posts/top-deputies")
def post_top_deputies(
    ano: Optional[int] = Query(None, ge=1900, le=2100, description="Year (default: last full year)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Optional month filter"),
    uf: Optional[str] = Query(None, min_length=2, max_length=2, description="UF filter (optional)"),
    limit: int = Query(10, ge=1, le=50, description="Ranking size"),
) -> Dict[str, Any]:
    """
    Generate a ready-to-publish text post (no AI) for social media:
    Top N deputies by total expenses in the selected period.
    """
    if ano is None:
        ano = _default_last_full_year()
    if uf is not None:
        uf = uf.strip().upper() or None
    s = load_settings()
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    try:
        driver = store._driver  # internal, OK for MVP
        totals = overview_totals(driver, ano, mes, uf=uf)
        ranking = top_deputies_by_total(driver, ano, mes, uf=uf, limit=limit, ascending=False, min_total=0.0)

        period_label = f"{ano}/{mes:02d}" if mes else f"{ano}"
        uf_label = f" — {uf}" if uf else ""
        title = f"Top {min(limit, len(ranking))} deputados que mais gastaram em {period_label}{uf_label}"

        lines = []
        lines.append(title)
        lines.append("")
        scope = f"(UF {uf})" if uf else "(global)"
        lines.append(
            f"Total {scope} no período: {_format_brl(totals.get('total', 0.0))} • "
            f"Registros: {totals.get('expense_records', 0)} • "
            f"Deputados com despesas: {totals.get('deputies', 0)}"
        )
        lines.append("")
        for i, r in enumerate(ranking, start=1):
            nome = r.get("deputy_nome") or f"Deputado {r.get('deputy_id')}"
            partido = r.get("partido") or "—"
            uf = r.get("uf") or "—"
            total_val = float(r.get("total") or 0)
            lines.append(f"{i}. {nome} ({partido}/{uf}) — {_format_brl(total_val)}")
        lines.append("")
        lines.append("Como auditar:")
        for r in ranking[: min(10, len(ranking))]:
            did = r.get("deputy_id")
            if did is None:
                continue
            link = f"/deputados/{did}?ano={ano}" + (f"&mes={mes}" if mes else "")
            lines.append(f"- {link}")
        lines.append("")
        lines.append(
            "Dica: no dashboard, clique em 'Top fornecedores' ou em um 'Tipo' para ver despesas e abrir comprovantes (url_documento) quando disponíveis."
        )
        lines.append("")
        lines.append("Disclaimer: indicador quantitativo baseado em dados públicos oficiais. Não é acusação.")

        text = "\n".join(lines)
        now = datetime.now(timezone.utc).isoformat()
        return {
            "title": title,
            "text": text,
            "period": {"ano": ano, "mes": mes, "uf": uf},
            "data": {"ranking": ranking, "totals": totals},
            "sources": {
                "generated_at": now,
                "db": ["overview_totals", "top_deputies_by_total"],
                "api": [
                    {
                        "endpoint": "/deputados/{id}/despesas",
                        "params": {"ano": ano, "mes": mes},
                        "note": "Este post é calculado a partir de despesas previamente ingeridas deste endpoint.",
                    }
                ],
                "ui_audit": {
                    "deputy_dashboard": "/deputados/{id}?ano=YYYY&mes=MM",
                    "supplier_audit": "/fornecedores/{supplier_id}?deputy_id={id}&ano=YYYY&mes=MM",
                    "type_audit": "/deputados/{id}/tipos/{tipo}?ano=YYYY&mes=MM",
                },
            },
            "disclaimer": "Indicador quantitativo baseado em dados públicos oficiais. Não é acusação.",
        }
    finally:
        store.close()


@app.get("/rankings/top-suppliers")
def top_suppliers_ranking(
    ano: Optional[int] = Query(None, ge=1900, le=2100, description="Year (default: last full year)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Optional month filter"),
    uf: Optional[str] = Query(None, min_length=2, max_length=2, description="UF filter (optional)"),
    limit: int = Query(10, ge=1, le=50, description="Ranking size"),
) -> Dict[str, Any]:
    """
    Top N suppliers by total received in the selected period.
    Note: UF filter is applied by the deputy's UF (payments made by deputies of that UF).
    """
    if ano is None:
        ano = _default_last_full_year()
    if uf is not None:
        uf = uf.strip().upper() or None
    s = load_settings()
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    try:
        driver = store._driver  # internal, OK for MVP
        totals = overview_totals(driver, ano, mes, uf=uf)
        suppliers = top_suppliers_global(driver, ano, mes, uf=uf, limit=limit)
        return {
            "period": {"ano": ano, "mes": mes, "uf": uf},
            "totals": totals,
            "top_suppliers": suppliers,
        }
    finally:
        store.close()


@app.get("/suppliers/{supplier_id}/expenses")
def supplier_expenses(
    supplier_id: str,
    deputy_id: Optional[int] = Query(None, ge=1, description="Optional deputy filter"),
    ano: Optional[int] = Query(None, ge=1900, le=2100, description="Year filter (optional)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Month filter (optional)"),
    uf: Optional[str] = Query(None, min_length=2, max_length=2, description="UF filter (optional)"),
    limit: int = Query(200, ge=1, le=1000, description="Max expense rows to return"),
    skip: int = Query(0, ge=0, le=200000, description="Pagination offset"),
    order_by: str = Query("data", description="Ordering: 'data' or 'valor'"),
    order_dir: str = Query("desc", description="Ordering direction: 'asc' or 'desc'"),
) -> Dict[str, Any]:
    """
    Audit endpoint: list expense rows paid to a supplier, including url_documento links.
    """
    s = load_settings()
    if uf is not None:
        uf = uf.strip().upper() or None
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    try:
        driver = store._driver  # internal, OK for MVP
        supplier = fetch_supplier_profile(driver, supplier_id)
        if not supplier:
            raise HTTPException(status_code=404, detail="Supplier not found in Neo4j.")
        deputy = fetch_deputy_profile(driver, deputy_id) if deputy_id is not None else None
        totals = totals_for_supplier(driver, supplier_id, deputy_id, ano, mes, uf=uf)
        rows = expenses_for_supplier(
            driver,
            supplier_id,
            deputy_id,
            ano,
            mes,
            uf=uf,
            limit=limit,
            skip=skip,
            order_by=order_by,
            order_dir=order_dir,
        )
        return {
            "supplier": supplier,
            "deputy": deputy,
            "period": {"ano": ano, "mes": mes, "uf": uf},
            "totals": totals,
            "paging": {"limit": limit, "skip": skip, "returned": len(rows)},
            "order": {"by": order_by, "dir": order_dir},
            "expenses": rows,
        }
    finally:
        store.close()


@app.get("/deputados/{deputy_id}/expenses-by-type")
def deputy_expenses_by_type(
    deputy_id: int,
    tipo: str = Query(..., description="Expense type (exact match)"),
    ano: Optional[int] = Query(None, ge=1900, le=2100, description="Year filter (optional)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Month filter (optional)"),
    limit: int = Query(200, ge=1, le=1000, description="Max expense rows to return"),
    skip: int = Query(0, ge=0, le=200000, description="Pagination offset"),
    order_by: str = Query("data", description="Ordering: 'data' or 'valor'"),
    order_dir: str = Query("desc", description="Ordering direction: 'asc' or 'desc'"),
) -> Dict[str, Any]:
    """
    Audit endpoint: list expense rows for a deputy filtered by a single expense type.
    Includes supplier + url_documento when available.
    """
    s = load_settings()
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    try:
        driver = store._driver  # internal, OK for MVP
        deputy = fetch_deputy_profile(driver, deputy_id)
        if not deputy:
            raise HTTPException(status_code=404, detail="Deputy not found in Neo4j. Run ingest first.")
        totals = totals_for_deputy_by_type(driver, deputy_id, tipo, ano, mes)
        rows = expenses_for_deputy_by_type(
            driver,
            deputy_id,
            tipo,
            ano,
            mes,
            limit=limit,
            skip=skip,
            order_by=order_by,
            order_dir=order_dir,
        )
        return {
            "deputy": deputy,
            "tipo": tipo,
            "period": {"ano": ano, "mes": mes},
            "totals": totals,
            "paging": {"limit": limit, "skip": skip, "returned": len(rows)},
            "order": {"by": order_by, "dir": order_dir},
            "expenses": rows,
        }
    finally:
        store.close()


@app.get("/deputados/search")
def search_deputados(
    nome: str = Query(..., description="Name query (partial match supported by API)"),
    limit: int = Query(15, ge=1, le=200, description="Max results to return"),
) -> Dict[str, Any]:
    s = load_settings()
    api = CamaraApiClient(s.camara_api_base_url)
    try:
        out = []
        for i, row in enumerate(api.iter_deputados(nome=nome)):
            if i >= limit:
                break
            out.append(
                {
                    "id": row.get("id"),
                    "nome": row.get("nome"),
                    "partido": row.get("siglaPartido"),
                    "uf": row.get("siglaUf"),
                    "foto": row.get("urlFoto"),
                }
            )
        return {"results": out, "limit": limit}
    finally:
        api.close()


@app.get("/deputados/{deputy_id}")
def get_deputado(deputy_id: int) -> Dict[str, Any]:
    s = load_settings()
    api = CamaraApiClient(s.camara_api_base_url)
    try:
        payload = api.get_deputado(deputy_id)
        deputy = parse_deputy_from_detail(payload)
        # Return stable keys for the UI (align with report profile):
        return {
            "id": deputy.id,
            "nome": deputy.nome,
            "uf": deputy.sigla_uf,
            "partido": deputy.sigla_partido,
            "foto": deputy.url_foto,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        api.close()


@app.post("/deputados/{deputy_id}/ingest")
def ingest_deputado(
    deputy_id: int,
    ano: int = Query(..., ge=1900, le=2100, description="Year (mandatory)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Month filter (optional)"),
    chunk_size: int = Query(500, ge=1, le=5000, description="Neo4j upsert batch size (rows)"),
    profile: bool = Query(False, description="Include ingestion performance breakdown"),
    ingest_expenses: bool = Query(True, description="Ingest despesas (expenses)"),
    ingest_events: bool = Query(False, description="Also ingest agenda events for the same year"),
    _auth: None = Depends(require_ingest_key),
) -> Dict[str, Any]:
    """
    Fetch deputy profile + expenses from official API and upsert into Neo4j.
    Returns rows_upserted and optionally profiling breakdown.
    """
    s = load_settings()
    api = CamaraApiClient(s.camara_api_base_url)
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    try:
        t0 = perf_counter()
        t_schema0 = perf_counter()
        store.init_schema()
        t_schema = perf_counter() - t_schema0

        t_dep0 = perf_counter()
        deputy_payload = api.get_deputado(deputy_id)
        deputy = parse_deputy_from_detail(deputy_payload)
        t_deputy = perf_counter() - t_dep0

        parsed = 0
        skipped = 0
        events_parsed = 0
        events_skipped = 0
        t_transform = 0.0
        t_db = 0.0
        n_upserted = 0
        n_events_upserted = 0

        if ingest_expenses:
            buf = []
            for row in api.iter_despesas(deputy.id, ano=ano, mes=mes):
                tt0 = perf_counter()
                e = parse_expense(row, deputy_id=deputy.id)
                t_transform += perf_counter() - tt0
                if e is None:
                    skipped += 1
                    continue
                parsed += 1
                buf.append(e)
                if len(buf) >= chunk_size:
                    td0 = perf_counter()
                    n_upserted += store.upsert_expenses(deputy, buf)
                    t_db += perf_counter() - td0
                    buf = []

            if buf:
                td0 = perf_counter()
                n_upserted += store.upsert_expenses(deputy, buf)
                t_db += perf_counter() - td0

        if ingest_events:
            ev_buf = []
            for ev_row in api.iter_eventos(deputy.id, ano=ano):
                tt0 = perf_counter()
                ev = parse_event(ev_row, ano=ano)
                t_transform += perf_counter() - tt0
                if ev is None:
                    events_skipped += 1
                    continue
                events_parsed += 1
                ev_buf.append(ev)
                if len(ev_buf) >= chunk_size:
                    td0 = perf_counter()
                    n_events_upserted += store.upsert_events(deputy, ev_buf)
                    t_db += perf_counter() - td0
                    ev_buf = []
            if ev_buf:
                td0 = perf_counter()
                n_events_upserted += store.upsert_events(deputy, ev_buf)
                t_db += perf_counter() - td0

        out: Dict[str, Any] = {
            "deputy": deputy.model_dump(),
            "period": {"ano": ano, "mes": mes},
            "expenses": {
                "enabled": bool(ingest_expenses),
                "rows_upserted": n_upserted,
                "parsed": parsed,
                "skipped": skipped,
            },
            "events": {
                "enabled": bool(ingest_events),
                "rows_upserted": n_events_upserted,
                "parsed": events_parsed,
                "skipped": events_skipped,
            },
        }
        if profile:
            total = perf_counter() - t0
            api_stats = api.stats
            avg_req_ms = (
                (api_stats.total_request_seconds / api_stats.request_count * 1000.0)
                if api_stats.request_count
                else 0.0
            )
            rps = (
                (api_stats.request_count / api_stats.total_request_seconds)
                if api_stats.total_request_seconds > 0
                else 0.0
            )
            out["profile"] = {
                "neo4j_init_schema_s": t_schema,
                "deputy_fetch_parse_s": t_deputy,
                "api": {
                    "request_count": api_stats.request_count,
                    "total_request_seconds": api_stats.total_request_seconds,
                    "avg_request_ms": avg_req_ms,
                    "requests_per_second": rps,
                    "total_response_mib": api_stats.total_response_bytes / 1024 / 1024,
                    "by_endpoint": {
                        k: {
                            "count": c,
                            "seconds": sec,
                            "avg_ms": (sec / c * 1000.0) if c else 0.0,
                            "mib": b / 1024 / 1024,
                        }
                        for k, (c, sec, b) in api_stats.by_endpoint.items()
                    },
                    "despesas_page_requests": api_stats.despesas_page_requests,
                    "eventos_page_requests": api_stats.eventos_page_requests,
                },
                "transform_s": t_transform,
                "neo4j_upsert_s": t_db,
                "neo4j_rows_per_s": (n_upserted / t_db) if t_db > 0 else 0.0,
                "total_s": total,
            }
        return out
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        api.close()
        store.close()


@app.post("/deputados/ingest-all")
def ingest_all_deputados(
    ano: int = Query(..., ge=1900, le=2100, description="Year (mandatory)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Month filter (optional)"),
    chunk_size: int = Query(500, ge=1, le=5000, description="Neo4j upsert batch size (rows)"),
    limit: Optional[int] = Query(None, ge=1, le=2000, description="Limit number of deputies to ingest (optional)"),
    skip: int = Query(0, ge=0, le=10000, description="Skip the first N deputies (useful to resume)"),
    continue_on_error: bool = Query(True, description="Continue ingesting other deputies if one fails"),
    include_details: bool = Query(False, description="Include per-deputy results in response (can be large)"),
    ingest_expenses: bool = Query(True, description="Ingest despesas (expenses) for each deputy"),
    ingest_events: bool = Query(False, description="Also ingest agenda events for each deputy for the same year"),
    progress_every: int = Query(25, ge=1, le=500, description="Log/persist progress every N deputies"),
    progress_path: Optional[str] = Query(
        None,
        description="Optional file path to persist progress snapshots as JSON (overwritten each update).",
    ),
    _auth: None = Depends(require_ingest_key),
) -> Dict[str, Any]:
    """
    Bulk ingestion:
    - lists deputies from the official endpoint (starting at /deputados?pagina=1)
    - ingests despesas for each deputy for the given year
    - upserts into Neo4j

    NOTE: This is synchronous and may take a long time for all deputies.
    """
    s = load_settings()
    api = CamaraApiClient(s.camara_api_base_url)
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    t0 = perf_counter()
    processed = 0
    skipped_initial = 0
    seen_valid = 0
    succeeded = 0
    failed = 0
    total_rows_upserted = 0
    total_events_upserted = 0
    results = []
    errors = []
    progress_file: Optional[Path] = None
    if progress_path:
        progress_file = Path(progress_path).expanduser().resolve()
        progress_file.parent.mkdir(parents=True, exist_ok=True)

    def persist_progress_snapshot(stage: str) -> None:
        if not progress_file:
            return
        snapshot = {
            "stage": stage,
            "period": {"ano": ano, "mes": mes},
            "processed": processed,
            "succeeded": succeeded,
            "failed": failed,
            "rows_upserted_total": total_rows_upserted,
            "event_rows_upserted_total": total_events_upserted,
            "elapsed_s": perf_counter() - t0,
            "expenses_enabled": bool(ingest_expenses),
            "events_enabled": bool(ingest_events),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        tmp = progress_file.with_suffix(progress_file.suffix + ".tmp")
        tmp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(progress_file)
    try:
        store.init_schema()
        logger.info(
            "bulk ingest start: ano=%s mes=%s limit=%s skip=%s chunk_size=%s expenses=%s events=%s progress_every=%s progress_path=%s",
            ano,
            mes,
            limit,
            skip,
            chunk_size,
            ingest_expenses,
            ingest_events,
            progress_every,
            str(progress_file) if progress_file else None,
        )
        persist_progress_snapshot("started")

        # Ensure we start from pagina=1 as requested; then follow anchor links via iter_deputados.
        # We do one explicit call to pagina=1 to align with the desired source URL, then we iterate.
        # (iter_deputados starts at /deputados by default which is effectively pagina=1, but we make it explicit.)
        _ = api._get("/deputados", params={"pagina": 1})

        for row in api.iter_deputados():
            if limit is not None and processed >= limit:
                break
            deputy_id = row.get("id")
            if not isinstance(deputy_id, int):
                continue

            seen_valid += 1
            if seen_valid <= skip:
                skipped_initial += 1
                continue

            processed += 1
            if processed % progress_every == 0:
                logger.info(
                    "bulk ingest progress: processed=%s succeeded=%s failed=%s elapsed_s=%.1f",
                    processed,
                    succeeded,
                    failed,
                    perf_counter() - t0,
                )
                persist_progress_snapshot("running")
            try:
                deputy_payload = api.get_deputado(deputy_id)
                deputy = parse_deputy_from_detail(deputy_payload)

                parsed = 0
                skipped = 0
                n_upserted = 0
                n_events_upserted = 0
                if ingest_expenses:
                    buf = []
                    for expense_row in api.iter_despesas(deputy.id, ano=ano, mes=mes):
                        e = parse_expense(expense_row, deputy_id=deputy.id)
                        if e is None:
                            skipped += 1
                            continue
                        parsed += 1
                        buf.append(e)
                        if len(buf) >= chunk_size:
                            n_upserted += store.upsert_expenses(deputy, buf)
                            buf = []
                    if buf:
                        n_upserted += store.upsert_expenses(deputy, buf)

                if ingest_events:
                    ev_buf = []
                    for ev_row in api.iter_eventos(deputy.id, ano=ano):
                        ev = parse_event(ev_row, ano=ano)
                        if ev is None:
                            continue
                        ev_buf.append(ev)
                        if len(ev_buf) >= chunk_size:
                            n_events_upserted += store.upsert_events(deputy, ev_buf)
                            ev_buf = []
                    if ev_buf:
                        n_events_upserted += store.upsert_events(deputy, ev_buf)

                succeeded += 1
                total_rows_upserted += n_upserted
                total_events_upserted += n_events_upserted
                if include_details:
                    results.append(
                        {
                            "deputy_id": deputy.id,
                            "nome": deputy.nome,
                            "rows_upserted": n_upserted,
                            "event_rows_upserted": n_events_upserted,
                            "parsed": parsed,
                            "skipped": skipped,
                        }
                    )
            except Exception as e:
                failed += 1
                err = {"deputy_id": deputy_id, "error": str(e)}
                errors.append(err)
                if not continue_on_error:
                    raise HTTPException(status_code=400, detail=err) from e

        out: Dict[str, Any] = {
            "period": {"ano": ano, "mes": mes},
            "skip": skip,
            "skipped_initial": skipped_initial,
            "processed": processed,
            "succeeded": succeeded,
            "failed": failed,
            "rows_upserted_total": total_rows_upserted,
            "event_rows_upserted_total": total_events_upserted,
            "duration_s": perf_counter() - t0,
            "expenses_enabled": bool(ingest_expenses),
            "events_enabled": bool(ingest_events),
        }
        if include_details:
            out["results"] = results
        if errors:
            out["errors"] = errors
        logger.info(
            "bulk ingest done: processed=%s succeeded=%s failed=%s rows_upserted_total=%s event_rows_upserted_total=%s duration_s=%.1f",
            processed,
            succeeded,
            failed,
            total_rows_upserted,
            total_events_upserted,
            out["duration_s"],
        )
        persist_progress_snapshot("finished")
        return out
    finally:
        api.close()
        store.close()


@app.get("/deputados/{deputy_id}/report")
def report_deputado(
    deputy_id: int,
    ano: Optional[int] = Query(None, ge=1900, le=2100, description="Year filter (optional)"),
    mes: Optional[int] = Query(None, ge=1, le=12, description="Month filter (optional)"),
    top_n: int = Query(10, ge=1, le=100, description="Top N suppliers for concentration"),
    supplier_limit: int = Query(30, ge=1, le=200, description="How many suppliers to return in aggregation"),
) -> Dict[str, Any]:
    s = load_settings()
    store = Neo4jStore(
        Neo4jConfig(
            uri=s.neo4j_uri,
            user=s.neo4j_user,
            password=s.neo4j_password,
            max_connection_lifetime_s=s.neo4j_max_connection_lifetime_s,
            liveness_check_timeout_s=s.neo4j_liveness_check_timeout_s,
            connection_acquisition_timeout_s=s.neo4j_connection_acquisition_timeout_s,
            max_connection_pool_size=s.neo4j_max_connection_pool_size,
            max_transaction_retry_time_s=s.neo4j_max_transaction_retry_time_s,
            write_retries=s.neo4j_write_retries,
        )
    )
    try:
        driver = store._driver  # internal, OK for MVP
        profile = fetch_deputy_profile(driver, deputy_id)
        if not profile:
            raise HTTPException(status_code=404, detail="Deputy not found in Neo4j. Run ingest first.")

        totals = totals_for_deputy(driver, deputy_id, ano, mes)
        by_supplier = by_supplier_for_deputy(driver, deputy_id, ano, mes, limit=supplier_limit)
        by_type = by_type_for_deputy(driver, deputy_id, ano, mes)

        concentration = concentration_top_n_for_deputy(driver, deputy_id, ano, mes, top_n=top_n)
        recurring = recurring_suppliers_for_deputy(driver, deputy_id, ano, mes, min_count=2, limit=supplier_limit)

        source = AnalysisSource(
            api_calls=[
                {
                    "endpoint": "/deputados/{id}/despesas",
                    "params": {"ano": ano, "mes": mes},
                    "note": "O relatório é calculado a partir de despesas previamente ingeridas deste endpoint.",
                }
            ]
        )

        return build_report(
            deputy=profile,
            period={"ano": ano, "mes": mes},
            totals=totals,
            by_supplier=by_supplier,
            by_type=by_type,
            concentration=concentration,
            recurring_suppliers=recurring,
            source=source,
        )
    finally:
        store.close()


