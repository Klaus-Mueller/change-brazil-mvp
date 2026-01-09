from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class AnalysisSource:
    """
    Minimal 'fonte citável' payload:
      - official API endpoints + parameters used
      - plus internal DB aggregation (Neo4j Cypher) for reproducibility
    """

    api_calls: List[Dict[str, Any]]


def build_report(
    deputy: Dict[str, Any],
    period: Dict[str, Any],
    totals: Dict[str, Any],
    by_supplier: List[Dict[str, Any]],
    by_type: List[Dict[str, Any]],
    concentration: Dict[str, Any],
    recurring_suppliers: List[Dict[str, Any]],
    source: AnalysisSource,
) -> Dict[str, Any]:
    return {
        "deputy": deputy,
        "period": period,
        "totals": totals,
        "aggregations": {
            "by_supplier": by_supplier,
            "by_type": by_type,
        },
        "indicators": {
            "concentration_top_n": concentration,
            "recurring_suppliers": recurring_suppliers,
        },
        "sources": {
            "api": source.api_calls,
        },
        "disclaimer": "Indicadores quantitativos baseados em dados públicos oficiais.",
    }


def compute_concentration(by_supplier: List[Dict[str, Any]], top_n: int) -> Dict[str, Any]:
    """
    by_supplier rows: {supplier_id, supplier_nome, total, count}
    """
    total = sum(float(r.get("total", 0) or 0) for r in by_supplier)
    top = by_supplier[: max(0, int(top_n))]
    top_total = sum(float(r.get("total", 0) or 0) for r in top)
    pct = (top_total / total) if total > 0 else 0.0
    return {
        "top_n": int(top_n),
        "total": total,
        "top_total": top_total,
        "pct_total_in_top_n": pct,
    }


def compute_recurring_suppliers(by_supplier: List[Dict[str, Any]], min_count: int = 2) -> List[Dict[str, Any]]:
    """
    Suppliers with repeated expense records (count >= min_count).
    """
    out = []
    for r in by_supplier:
        c = int(r.get("count", 0) or 0)
        if c >= min_count:
            out.append(
                {
                    "supplier_id": r.get("supplier_id"),
                    "supplier_nome": r.get("supplier_nome"),
                    "expense_records": c,
                    "total": float(r.get("total", 0) or 0),
                }
            )
    return out


