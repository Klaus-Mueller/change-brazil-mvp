from __future__ import annotations

from typing import Any, Dict, List, Optional

from neo4j import GraphDatabase


def fetch_deputy_profile(driver, deputy_id: int) -> Optional[Dict[str, Any]]:
    with driver.session() as session:
        rec = session.run(
            "MATCH (d:Deputy {id: $id}) RETURN d.id AS id, d.nome AS nome, d.uf AS uf, d.partido AS partido, d.foto AS foto",
            id=deputy_id,
        ).single()
        if not rec:
            return None
        return {
            "id": int(rec["id"]),
            "nome": rec["nome"],
            "uf": rec["uf"],
            "partido": rec["partido"],
            "foto": rec["foto"],
        }


def totals_for_deputy(driver, deputy_id: int, ano: Optional[int], mes: Optional[int]) -> Dict[str, Any]:
    where = _period_where("e", ano, mes)
    with driver.session() as session:
        rec = session.run(
            f"""
            MATCH (e:Expense)
            WHERE e.deputy_id = $id {where}
            RETURN coalesce(sum(e.valor), 0) AS total, count(e) AS count
            """,
            id=deputy_id,
            ano=ano,
            mes=mes,
        ).single()
        return {"total": float(rec["total"] or 0), "expense_records": int(rec["count"] or 0)}


def by_supplier_for_deputy(
    driver, deputy_id: int, ano: Optional[int], mes: Optional[int], limit: int = 20
) -> List[Dict[str, Any]]:
    where = _period_where("e", ano, mes)
    with driver.session() as session:
        res = session.run(
            f"""
            MATCH (e:Expense)<-[:MADE_EXPENSE]-(:Deputy {{id: $id}})
            MATCH (e)-[:PAID_TO]->(s:Supplier)
            WHERE 1=1 {where}
            RETURN s.id AS supplier_id, s.nome AS supplier_nome, sum(e.valor) AS total, count(e) AS count
            ORDER BY total DESC
            LIMIT $limit
            """,
            id=deputy_id,
            ano=ano,
            mes=mes,
            limit=limit,
        )
        out = []
        for r in res:
            out.append(
                {
                    "supplier_id": r["supplier_id"],
                    "supplier_nome": r["supplier_nome"],
                    "total": float(r["total"] or 0),
                    "count": int(r["count"] or 0),
                }
            )
        return out


def by_type_for_deputy(driver, deputy_id: int, ano: Optional[int], mes: Optional[int]) -> List[Dict[str, Any]]:
    where = _period_where("e", ano, mes)
    with driver.session() as session:
        res = session.run(
            f"""
            MATCH (e:Expense)
            WHERE e.deputy_id = $id {where}
            RETURN e.tipo AS tipo, sum(e.valor) AS total, count(e) AS count
            ORDER BY total DESC
            """,
            id=deputy_id,
            ano=ano,
            mes=mes,
        )
        out = []
        for r in res:
            out.append(
                {
                    "tipo": r["tipo"],
                    "total": float(r["total"] or 0),
                    "count": int(r["count"] or 0),
                }
            )
        return out


def concentration_top_n_for_deputy(
    driver, deputy_id: int, ano: Optional[int], mes: Optional[int], top_n: int
) -> Dict[str, Any]:
    """
    Computes concentration:
      - total
      - top_total (sum of top N suppliers)
      - pct_total_in_top_n
      - top_suppliers (supplier_id, supplier_nome, total)
    """
    where = _period_where("e", ano, mes)
    with driver.session() as session:
        rec = session.run(
            f"""
            MATCH (e:Expense)<-[:MADE_EXPENSE]-(:Deputy {{id: $id}})
            WHERE 1=1 {where}
            WITH coalesce(sum(e.valor), 0) AS total
            CALL () {{
              WITH $id AS id, $ano AS ano, $mes AS mes
              MATCH (e:Expense)<-[:MADE_EXPENSE]-(:Deputy {{id: id}})
              MATCH (e)-[:PAID_TO]->(s:Supplier)
              WHERE 1=1 {_period_where("e", ano, mes)}
              RETURN s.id AS supplier_id, s.nome AS supplier_nome, sum(e.valor) AS supplier_total
              ORDER BY supplier_total DESC
              LIMIT $top_n
            }}
            WITH total, collect({{supplier_id: supplier_id, supplier_nome: supplier_nome, total: supplier_total}}) AS top_rows
            WITH total, top_rows, reduce(t = 0.0, r IN top_rows | t + coalesce(r.total, 0)) AS top_total
            RETURN total AS total, top_total AS top_total,
                   CASE WHEN total = 0 THEN 0 ELSE top_total / total END AS pct,
                   top_rows AS top_suppliers
            """,
            id=deputy_id,
            ano=ano,
            mes=mes,
            top_n=int(top_n),
        ).single()
        if not rec:
            return {"top_n": int(top_n), "total": 0.0, "top_total": 0.0, "pct_total_in_top_n": 0.0, "top_suppliers": []}
        return {
            "top_n": int(top_n),
            "total": float(rec["total"] or 0),
            "top_total": float(rec["top_total"] or 0),
            "pct_total_in_top_n": float(rec["pct"] or 0),
            "top_suppliers": [
                {
                    "supplier_id": r.get("supplier_id"),
                    "supplier_nome": r.get("supplier_nome"),
                    "total": float(r.get("total") or 0),
                }
                for r in (rec["top_suppliers"] or [])
                if isinstance(r, dict)
            ],
        }


def recurring_suppliers_for_deputy(
    driver,
    deputy_id: int,
    ano: Optional[int],
    mes: Optional[int],
    min_count: int = 2,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    """
    Suppliers with repeated expense records (count >= min_count), ordered by total desc.
    """
    where = _period_where("e", ano, mes)
    with driver.session() as session:
        res = session.run(
            f"""
            MATCH (e:Expense)<-[:MADE_EXPENSE]-(:Deputy {{id: $id}})
            MATCH (e)-[:PAID_TO]->(s:Supplier)
            WHERE 1=1 {where}
            WITH s, count(e) AS expense_records, sum(e.valor) AS total
            WHERE expense_records >= $min_count
            RETURN s.id AS supplier_id, s.nome AS supplier_nome, expense_records, total
            ORDER BY total DESC
            LIMIT $limit
            """,
            id=deputy_id,
            ano=ano,
            mes=mes,
            min_count=int(min_count),
            limit=int(limit),
        )
        out: List[Dict[str, Any]] = []
        for r in res:
            out.append(
                {
                    "supplier_id": r["supplier_id"],
                    "supplier_nome": r["supplier_nome"],
                    "expense_records": int(r["expense_records"] or 0),
                    "total": float(r["total"] or 0),
                }
            )
        return out


def _period_where(var: str, ano: Optional[int], mes: Optional[int]) -> str:
    if ano is None and mes is None:
        return ""
    if ano is not None and mes is None:
        return f" AND {var}.ano = $ano"
    if ano is None and mes is not None:
        return f" AND {var}.mes = $mes"
    return f" AND {var}.ano = $ano AND {var}.mes = $mes"


def _uf_where(var: str, uf: Optional[str]) -> str:
    if not uf:
        return ""
    return f" AND {var}.uf = $uf"


def fetch_supplier_profile(driver, supplier_id: str) -> Optional[Dict[str, Any]]:
    with driver.session() as session:
        rec = session.run(
            "MATCH (s:Supplier {id: $id}) RETURN s.id AS id, s.nome AS nome",
            id=supplier_id,
        ).single()
        if not rec:
            return None
        return {"id": rec["id"], "nome": rec["nome"]}


def totals_for_supplier(
    driver,
    supplier_id: str,
    deputy_id: Optional[int],
    ano: Optional[int],
    mes: Optional[int],
    uf: Optional[str] = None,
) -> Dict[str, Any]:
    where = _period_where("e", ano, mes)
    deputy_where = "" if deputy_id is None else " AND e.deputy_id = $deputy_id"
    uf_where = _uf_where("d", uf)
    with driver.session() as session:
        rec = session.run(
            f"""
            MATCH (s:Supplier {{id: $supplier_id}})
            MATCH (e:Expense)-[:PAID_TO]->(s)
            MATCH (d:Deputy {{id: e.deputy_id}})
            WHERE 1=1 {where} {deputy_where} {uf_where}
            RETURN coalesce(sum(e.valor), 0) AS total, count(e) AS count
            """,
            supplier_id=supplier_id,
            deputy_id=deputy_id,
            ano=ano,
            mes=mes,
            uf=uf,
        ).single()
        return {"total": float(rec["total"] or 0), "expense_records": int(rec["count"] or 0)}


def expenses_for_supplier(
    driver,
    supplier_id: str,
    deputy_id: Optional[int],
    ano: Optional[int],
    mes: Optional[int],
    uf: Optional[str] = None,
    limit: int = 200,
    skip: int = 0,
    order_by: str = "data",
    order_dir: str = "desc",
) -> List[Dict[str, Any]]:
    """
    Expense rows for auditing a supplier. Returns a page of rows ordered by value desc.
    """
    where = _period_where("e", ano, mes)
    deputy_where = "" if deputy_id is None else " AND e.deputy_id = $deputy_id"
    uf_where = _uf_where("d", uf)
    ob = (order_by or "data").lower().strip()
    od = (order_dir or "desc").lower().strip()
    if od not in {"asc", "desc"}:
        od = "desc"
    if ob in {"data", "date", "data_documento"}:
        order_clause = f"ORDER BY data_documento {od}, valor DESC"
    elif ob in {"valor", "value"}:
        order_clause = f"ORDER BY valor {od}, data_documento DESC"
    else:
        # Fallback: keep deterministic ordering
        order_clause = "ORDER BY valor DESC, data_documento DESC"
    with driver.session() as session:
        res = session.run(
            f"""
            MATCH (s:Supplier {{id: $supplier_id}})
            MATCH (e:Expense)-[:PAID_TO]->(s)
            MATCH (d:Deputy {{id: e.deputy_id}})
            WHERE 1=1 {where} {deputy_where} {uf_where}
            RETURN
              e.key AS key,
              e.deputy_id AS deputy_id,
              d.nome AS deputy_nome,
              e.ano AS ano,
              e.mes AS mes,
              e.tipo AS tipo,
              e.valor AS valor,
              e.documento AS documento,
              e.data_documento AS data_documento,
              e.descricao AS descricao,
              e.url_documento AS url_documento
            {order_clause}
            SKIP $skip
            LIMIT $limit
            """,
            supplier_id=supplier_id,
            deputy_id=deputy_id,
            ano=ano,
            mes=mes,
            uf=uf,
            skip=int(skip),
            limit=int(limit),
        )
        out: List[Dict[str, Any]] = []
        for r in res:
            out.append(
                {
                    "key": r["key"],
                    "deputy_id": int(r["deputy_id"]) if r["deputy_id"] is not None else None,
                    "deputy_nome": r.get("deputy_nome"),
                    "ano": int(r["ano"]) if r["ano"] is not None else None,
                    "mes": int(r["mes"]) if r["mes"] is not None else None,
                    "tipo": r.get("tipo"),
                    "valor": float(r["valor"] or 0),
                    "documento": r.get("documento"),
                    "data_documento": r.get("data_documento"),
                    "descricao": r.get("descricao"),
                    "url_documento": r.get("url_documento"),
                }
            )
        return out


def overview_totals(driver, ano: Optional[int], mes: Optional[int], uf: Optional[str] = None) -> Dict[str, Any]:
    """
    Global totals for the selected period (across all deputies).
    """
    where = _period_where("e", ano, mes)
    uf_where = _uf_where("d", uf)
    with driver.session() as session:
        rec = session.run(
            f"""
            MATCH (e:Expense)
            MATCH (d:Deputy {{id: e.deputy_id}})
            WHERE 1=1 {where} {uf_where}
            RETURN
              coalesce(sum(e.valor), 0) AS total,
              count(e) AS expense_records,
              count(DISTINCT e.deputy_id) AS deputies
            """,
            ano=ano,
            mes=mes,
            uf=uf,
        ).single()
        return {
            "total": float(rec["total"] or 0),
            "expense_records": int(rec["expense_records"] or 0),
            "deputies": int(rec["deputies"] or 0),
        }


def top_deputies_by_total(
    driver,
    ano: Optional[int],
    mes: Optional[int],
    uf: Optional[str] = None,
    limit: int = 10,
    ascending: bool = False,
    min_total: float = 0.0,
) -> List[Dict[str, Any]]:
    """
    Top (or bottom) deputies by total expenses in the period.
    By default, includes totals == 0 unless min_total > 0.
    """
    where = _period_where("e", ano, mes)
    uf_where = _uf_where("d", uf)
    order = "ASC" if ascending else "DESC"
    with driver.session() as session:
        res = session.run(
            f"""
            MATCH (d:Deputy)-[:MADE_EXPENSE]->(e:Expense)
            WHERE 1=1 {where} {uf_where}
            WITH d, coalesce(sum(e.valor), 0) AS total, count(e) AS expense_records
            WHERE total >= $min_total
            RETURN d.id AS deputy_id, d.nome AS deputy_nome, d.partido AS partido, d.uf AS uf, d.foto AS foto,
                   total AS total, expense_records AS expense_records
            ORDER BY total {order}
            LIMIT $limit
            """,
            ano=ano,
            mes=mes,
            uf=uf,
            limit=int(limit),
            min_total=float(min_total),
        )
        out: List[Dict[str, Any]] = []
        for r in res:
            out.append(
                {
                    "deputy_id": int(r["deputy_id"]),
                    "deputy_nome": r["deputy_nome"],
                    "partido": r["partido"],
                    "uf": r["uf"],
                    "foto": r.get("foto"),
                    "total": float(r["total"] or 0),
                    "expense_records": int(r["expense_records"] or 0),
                }
            )
        return out


def totals_for_deputy_by_type(
    driver, deputy_id: int, tipo: str, ano: Optional[int], mes: Optional[int]
) -> Dict[str, Any]:
    where = _period_where("e", ano, mes)
    with driver.session() as session:
        rec = session.run(
            f"""
            MATCH (e:Expense)
            WHERE e.deputy_id = $id AND e.tipo = $tipo {where}
            RETURN coalesce(sum(e.valor), 0) AS total, count(e) AS count
            """,
            id=deputy_id,
            tipo=tipo,
            ano=ano,
            mes=mes,
        ).single()
        return {"total": float(rec["total"] or 0), "expense_records": int(rec["count"] or 0)}


def expenses_for_deputy_by_type(
    driver,
    deputy_id: int,
    tipo: str,
    ano: Optional[int],
    mes: Optional[int],
    limit: int = 200,
    skip: int = 0,
    order_by: str = "data",
    order_dir: str = "desc",
) -> List[Dict[str, Any]]:
    where = _period_where("e", ano, mes)
    ob = (order_by or "data").lower().strip()
    od = (order_dir or "desc").lower().strip()
    if od not in {"asc", "desc"}:
        od = "desc"
    if ob in {"data", "date", "data_documento"}:
        order_clause = f"ORDER BY data_documento {od}, valor DESC"
    elif ob in {"valor", "value"}:
        order_clause = f"ORDER BY valor {od}, data_documento DESC"
    else:
        order_clause = "ORDER BY valor DESC, data_documento DESC"

    with driver.session() as session:
        res = session.run(
            f"""
            MATCH (e:Expense)
            WHERE e.deputy_id = $id AND e.tipo = $tipo {where}
            OPTIONAL MATCH (e)-[:PAID_TO]->(s:Supplier)
            RETURN
              e.key AS key,
              e.ano AS ano,
              e.mes AS mes,
              e.tipo AS tipo,
              e.valor AS valor,
              e.documento AS documento,
              e.data_documento AS data_documento,
              e.descricao AS descricao,
              e.url_documento AS url_documento,
              s.id AS supplier_id,
              s.nome AS supplier_nome
            {order_clause}
            SKIP $skip
            LIMIT $limit
            """,
            id=deputy_id,
            tipo=tipo,
            ano=ano,
            mes=mes,
            skip=int(skip),
            limit=int(limit),
        )
        out: List[Dict[str, Any]] = []
        for r in res:
            out.append(
                {
                    "key": r["key"],
                    "ano": int(r["ano"]) if r["ano"] is not None else None,
                    "mes": int(r["mes"]) if r["mes"] is not None else None,
                    "tipo": r.get("tipo"),
                    "valor": float(r["valor"] or 0),
                    "documento": r.get("documento"),
                    "data_documento": r.get("data_documento"),
                    "descricao": r.get("descricao"),
                    "url_documento": r.get("url_documento"),
                    "supplier_id": r.get("supplier_id"),
                    "supplier_nome": r.get("supplier_nome"),
                }
            )
        return out


def top_suppliers_global(
    driver, ano: Optional[int], mes: Optional[int], uf: Optional[str] = None, limit: int = 10
) -> List[Dict[str, Any]]:
    """
    Top suppliers across all deputies by total spent in period.
    """
    where = _period_where("e", ano, mes)
    uf_where = _uf_where("d", uf)
    with driver.session() as session:
        res = session.run(
            f"""
            MATCH (e:Expense)-[:PAID_TO]->(s:Supplier)
            MATCH (d:Deputy {{id: e.deputy_id}})
            WHERE 1=1 {where} {uf_where}
            RETURN s.id AS supplier_id, s.nome AS supplier_nome,
                   sum(e.valor) AS total,
                   count(e) AS expense_records,
                   count(DISTINCT e.deputy_id) AS deputies
            ORDER BY total DESC
            LIMIT $limit
            """,
            ano=ano,
            mes=mes,
            uf=uf,
            limit=int(limit),
        )
        out: List[Dict[str, Any]] = []
        for r in res:
            out.append(
                {
                    "supplier_id": r["supplier_id"],
                    "supplier_nome": r["supplier_nome"],
                    "total": float(r["total"] or 0),
                    "expense_records": int(r["expense_records"] or 0),
                    "deputies": int(r["deputies"] or 0),
                }
            )
        return out


