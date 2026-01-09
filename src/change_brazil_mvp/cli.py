from __future__ import annotations

import json
from typing import Optional
from time import perf_counter

import typer
from rich.console import Console

from .analysis import AnalysisSource, build_report
from .camara_api import CamaraApiClient, ApiSource
from .neo4j_store import Neo4jConfig, Neo4jStore
from .queries import (
    by_supplier_for_deputy,
    by_type_for_deputy,
    concentration_top_n_for_deputy,
    fetch_deputy_profile,
    recurring_suppliers_for_deputy,
    totals_for_deputy,
)
from .settings import load_settings
from .transform import parse_deputy_from_detail, parse_event, parse_expense


app = typer.Typer(add_completion=False, help="change-brazil-mvp (CLI/JSON)")
console = Console()


@app.command()
def init_db() -> None:
    """
    Initialize Neo4j constraints/indexes for MVP schema.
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
        store.init_schema()
        console.print("[green]Neo4j schema initialized.[/green]")
    finally:
        store.close()


@app.command()
def ingest(
    deputy_id: int = typer.Option(..., help="Deputy ID (Câmara)"),
    ano: int = typer.Option(..., help="Year (mandatory)"),
    mes: Optional[int] = typer.Option(None, help="Month filter (optional)"),
    chunk_size: int = typer.Option(500, help="Neo4j upsert batch size (rows)"),
    profile: bool = typer.Option(False, "--profile", help="Print ingestion performance breakdown"),
    ingest_events: bool = typer.Option(False, "--ingest-events", help="Also ingest agenda events (Event) for the year"),
    ingest_expenses: bool = typer.Option(True, "--ingest-expenses/--no-ingest-expenses", help="Ingest despesas (Expense)"),
) -> None:
    """
    Fetch deputy profile + expenses from official API and upsert into Neo4j.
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

            console.print(f"[green]Ingested {n_upserted} expense records (upsert).[/green]")
        else:
            console.print("[yellow]Skipped expense ingestion (--no-ingest-expenses).[/yellow]")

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
            console.print(f"[green]Ingested {n_events_upserted} event records (upsert).[/green]")

        if profile:
            total = perf_counter() - t0
            api_stats = api.stats
            console.print("\n[bold]Ingestion profile[/bold]")
            console.print(f"- Neo4j init_schema: {t_schema:.2f}s")
            console.print(f"- Deputy fetch+parse: {t_deputy:.2f}s")
            avg_req_ms = (api_stats.total_request_seconds / api_stats.request_count * 1000.0) if api_stats.request_count else 0.0
            rps = (api_stats.request_count / api_stats.total_request_seconds) if api_stats.total_request_seconds > 0 else 0.0
            console.print(
                f"- API requests: {api_stats.request_count} | "
                f"{api_stats.total_request_seconds:.2f}s | "
                f"avg={avg_req_ms:.1f}ms | "
                f"{rps:.2f} req/s | "
                f"{api_stats.total_response_bytes/1024/1024:.2f} MiB"
            )
            if api_stats.by_endpoint:
                console.print("  - API breakdown:")
                for k, (c, sec, b) in sorted(api_stats.by_endpoint.items(), key=lambda kv: kv[1][1], reverse=True):
                    avg_ms = (sec / c * 1000.0) if c else 0.0
                    console.print(f"    - {k}: {c} req | {sec:.2f}s | avg={avg_ms:.1f}ms | {b/1024/1024:.2f} MiB")
            console.print(
                f"  - despesas pagination: page_requests={api_stats.despesas_page_requests}"
            )
            console.print(
                f"  - eventos pagination: page_requests={api_stats.eventos_page_requests}"
            )
            console.print(f"- Transform (parse_expense): {t_transform:.2f}s | parsed={parsed} skipped={skipped}")
            rows_per_s = (n_upserted / t_db) if t_db > 0 else 0.0
            console.print(
                f"- Neo4j upsert time: {t_db:.2f}s | rows_upserted={n_upserted} | chunk_size={chunk_size} | {rows_per_s:.1f} rows/s"
            )
            console.print(f"- TOTAL: {total:.2f}s")
    finally:
        api.close()
        store.close()


@app.command()
def search(
    nome: str = typer.Option(..., help="Name query (partial match supported by API)"),
    limit: int = typer.Option(15, help="Max results to print"),
) -> None:
    """
    Search deputies by name using GET /deputados?nome=...
    Prints JSON list (id, nome, partido, uf, foto).
    """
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
        print(json.dumps(out, ensure_ascii=False, indent=2))
    finally:
        api.close()


@app.command()
def report(
    deputy_id: int = typer.Option(..., help="Deputy ID (Câmara)"),
    ano: Optional[int] = typer.Option(None, help="Year filter (optional)"),
    mes: Optional[int] = typer.Option(None, help="Month filter (optional)"),
    top_n: int = typer.Option(10, help="Top N suppliers for concentration"),
    supplier_limit: int = typer.Option(30, help="How many suppliers to return in aggregation"),
) -> None:
    """
    Compute MVP indicators from Neo4j and print JSON report.
    NOTE: Requires data previously ingested.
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
        driver = store._driver  # internal, but OK for MVP
        profile = fetch_deputy_profile(driver, deputy_id)
        if not profile:
            raise typer.Exit(code=2)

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

        report_obj = build_report(
            deputy=profile,
            period={"ano": ano, "mes": mes},
            totals=totals,
            by_supplier=by_supplier,
            by_type=by_type,
            concentration=concentration,
            recurring_suppliers=recurring,
            source=source,
        )
        print(json.dumps(report_obj, ensure_ascii=False, indent=2))
    finally:
        store.close()


def main() -> None:
    app()


if __name__ == "__main__":
    main()


