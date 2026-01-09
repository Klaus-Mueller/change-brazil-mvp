from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from .domain import Deputy, Event, Expense


def parse_deputy_from_list_item(row: Dict[str, Any]) -> Deputy:
    """
    Parses an item from GET /deputados 'dados' list.
    """
    return Deputy.model_validate(row)


def parse_deputy_from_detail(payload: Dict[str, Any]) -> Deputy:
    """
    Parses payload from GET /deputados/{id}.
    """
    dados = payload.get("dados") or {}
    if not isinstance(dados, dict):
        raise ValueError("Unexpected /deputados/{id} payload")
    # Detail payload shape: deputy attributes are nested under `ultimoStatus`
    # (e.g. nome, siglaUf, siglaPartido, urlFoto).
    ultimo = dados.get("ultimoStatus") or {}
    if not isinstance(ultimo, dict):
        ultimo = {}

    normalized = {
        "id": dados.get("id") or ultimo.get("id"),
        "nome": ultimo.get("nome") or dados.get("nome"),
        "siglaUf": ultimo.get("siglaUf") or dados.get("siglaUf"),
        "siglaPartido": ultimo.get("siglaPartido") or dados.get("siglaPartido"),
        "urlFoto": ultimo.get("urlFoto") or dados.get("urlFoto"),
    }
    return Deputy.model_validate(normalized)


def parse_expense(row: Dict[str, Any], deputy_id: int) -> Optional[Expense]:
    """
    Tries to normalize a row from GET /deputados/{id}/despesas.
    We keep MVP fields only, and make supplier id deterministic.
    """
    if not isinstance(row, dict):
        return None

    ano = row.get("ano")
    mes = row.get("mes")
    tipo = row.get("tipoDespesa") or row.get("tipo") or ""
    valor = row.get("valorDocumento") or row.get("valor") or 0
    descricao = (
        _str_or_none(row.get("descricao"))
        or _str_or_none(row.get("descricaoServico"))
        or _str_or_none(row.get("descricaoDespesa"))
    )
    url_documento = _str_or_none(row.get("urlDocumento"))

    supplier_id, supplier_nome = _supplier_identity(row)

    if ano is None or mes is None:
        return None

    try:
        return Expense(
            deputy_id=deputy_id,
            ano=int(ano),
            mes=int(mes),
            tipo=str(tipo),
            valor=float(valor or 0),
            supplier_id=supplier_id,
            supplier_nome=supplier_nome,
            documento=_str_or_none(row.get("numDocumento")),
            dataDocumento=_str_or_none(row.get("dataDocumento")),
            descricao=descricao,
            urlDocumento=url_documento,
        )
    except Exception:
        return None


def parse_event(row: Dict[str, Any], ano: int) -> Optional[Event]:
    """
    Tries to normalize a row from GET /deputados/{id}/eventos.
    We keep a minimal subset and also derive (ano, mes) from data_inicio when possible.
    """
    if not isinstance(row, dict):
        return None

    raw_id = row.get("id")
    if raw_id is None:
        return None
    try:
        event_id = int(raw_id)
    except Exception:
        return None

    # Common fields in list payloads:
    # - dataHoraInicio / dataHoraFim (or sometimes dataInicio/dataFim)
    data_inicio = _str_or_none(row.get("dataHoraInicio")) or _str_or_none(row.get("dataInicio"))
    data_fim = _str_or_none(row.get("dataHoraFim")) or _str_or_none(row.get("dataFim"))
    descricao = _str_or_none(row.get("descricao")) or _str_or_none(row.get("titulo"))
    situacao = _str_or_none(row.get("situacao"))
    descricao_tipo = _str_or_none(row.get("descricaoTipo")) or _str_or_none(row.get("descricaoTipoEvento"))
    local_externo = _str_or_none(row.get("localExterno"))
    url_registro = _str_or_none(row.get("urlRegistro"))

    derived_ano, derived_mes = _derive_year_month(data_inicio)
    if derived_ano is None:
        derived_ano = int(ano)

    # If we can infer the year and it's not the requested year, skip.
    if derived_ano is not None and int(derived_ano) != int(ano):
        return None

    try:
        return Event(
            id=event_id,
            dataHoraInicio=data_inicio,
            dataHoraFim=data_fim,
            descricao=descricao,
            situacao=situacao,
            descricaoTipo=descricao_tipo,
            localExterno=local_externo,
            urlRegistro=url_registro,
            ano=int(derived_ano) if derived_ano is not None else None,
            mes=int(derived_mes) if derived_mes is not None else None,
        )
    except Exception:
        return None


def _supplier_identity(row: Dict[str, Any]) -> Tuple[str, str]:
    """
    Supplier ID rule (MVP):
      - Prefer CNPJ/CPF when present, else fall back to normalized supplier name.
    """
    raw_id = row.get("cnpjCpfFornecedor")
    nome = _str_or_none(row.get("nomeFornecedor")) or "FORNECEDOR_DESCONHECIDO"
    if raw_id is not None and str(raw_id).strip():
        supplier_id = f"doc:{str(raw_id).strip()}"
    else:
        supplier_id = f"name:{_normalize_nome(nome)}"
    return supplier_id, nome


def _normalize_nome(s: str) -> str:
    return " ".join(s.strip().upper().split())


def _str_or_none(v: Any) -> Optional[str]:
    if v is None:
        return None
    s = str(v).strip()
    return s if s else None


def _derive_year_month(dt: Optional[str]) -> Tuple[Optional[int], Optional[int]]:
    """
    Best-effort extraction from ISO-like strings:
      - 'YYYY-MM-DD'
      - 'YYYY-MM-DDTHH:MM:SS...'
    """
    if not dt:
        return None, None
    # keep only date part
    date_part = dt.split("T", 1)[0].strip()
    parts = date_part.split("-")
    if len(parts) < 2:
        return None, None
    y, m = parts[0], parts[1]
    if not (y.isdigit() and m.isdigit()):
        return None, None
    try:
        return int(y), int(m)
    except Exception:
        return None, None


