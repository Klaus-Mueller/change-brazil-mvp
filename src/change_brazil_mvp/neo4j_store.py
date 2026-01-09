from __future__ import annotations

from dataclasses import dataclass
from time import sleep
from typing import Callable
from typing import Iterable, Optional

from neo4j import GraphDatabase, ManagedTransaction
from neo4j.exceptions import ServiceUnavailable, SessionExpired

from .domain import Deputy, Event, Expense


@dataclass(frozen=True)
class Neo4jConfig:
    uri: str
    user: str
    password: str
    # Driver tuning
    max_connection_lifetime_s: int = 300
    liveness_check_timeout_s: int = 300
    connection_acquisition_timeout_s: int = 30
    max_connection_pool_size: int = 50
    max_transaction_retry_time_s: int = 60
    # Extra safety retries around execute_write for connection resets.
    write_retries: int = 5


class Neo4jStore:
    def __init__(self, cfg: Neo4jConfig) -> None:
        self._cfg = cfg
        self._driver = _make_driver(cfg)

    def close(self) -> None:
        self._driver.close()

    def _recreate_driver(self) -> None:
        try:
            self._driver.close()
        except Exception:
            pass
        self._driver = _make_driver(self._cfg)

    def _execute_write_with_retry(self, fn: Callable, *args):
        attempts = max(1, int(self._cfg.write_retries))
        last_err: Exception | None = None
        for i in range(attempts):
            try:
                with self._driver.session() as session:
                    return session.execute_write(fn, *args)
            except (ServiceUnavailable, SessionExpired, ConnectionResetError, OSError) as e:
                last_err = e
                if i >= attempts - 1:
                    raise
                # Backoff and recreate driver (pool) before retrying.
                self._recreate_driver()
                sleep(min(2.0 * (2**i), 10.0))
        if last_err:
            raise last_err

    def init_schema(self) -> None:
        """
        Creates constraints/indexes for MVP nodes.
        """
        stmts = [
            "CREATE CONSTRAINT deputy_id IF NOT EXISTS FOR (d:Deputy) REQUIRE d.id IS UNIQUE",
            "CREATE CONSTRAINT supplier_id IF NOT EXISTS FOR (s:Supplier) REQUIRE s.id IS UNIQUE",
            # Expense is modeled as an event node. We enforce uniqueness via synthetic key.
            "CREATE CONSTRAINT expense_key IF NOT EXISTS FOR (e:Expense) REQUIRE e.key IS UNIQUE",
            "CREATE CONSTRAINT event_id IF NOT EXISTS FOR (ev:Event) REQUIRE ev.id IS UNIQUE",
            "CREATE INDEX expense_deputy IF NOT EXISTS FOR (e:Expense) ON (e.deputy_id)",
            "CREATE INDEX expense_tipo IF NOT EXISTS FOR (e:Expense) ON (e.tipo)",
            "CREATE INDEX expense_ano_mes IF NOT EXISTS FOR (e:Expense) ON (e.ano, e.mes)",
            "CREATE INDEX event_ano_mes IF NOT EXISTS FOR (ev:Event) ON (ev.ano, ev.mes)",
        ]
        with self._driver.session() as session:
            for stmt in stmts:
                # schema setup is small; retry if the connection is stale
                try:
                    session.run(stmt)
                except (ServiceUnavailable, SessionExpired, ConnectionResetError, OSError):
                    self._recreate_driver()
                    with self._driver.session() as s2:
                        s2.run(stmt)

    def upsert_deputy(self, deputy: Deputy) -> None:
        self._execute_write_with_retry(_tx_upsert_deputy, deputy.model_dump(by_alias=False))

    def upsert_expenses(self, deputy: Deputy, expenses: Iterable[Expense]) -> int:
        """
        Upserts deputy and a stream of expenses+suppliers. Returns count processed.
        """
        rows = []
        for e in expenses:
            rows.append(
                {
                    "deputy": deputy.model_dump(by_alias=False),
                    "expense": e.model_dump(by_alias=False),
                }
            )

        return int(self._execute_write_with_retry(_tx_upsert_expense_rows, rows))

    def upsert_events(self, deputy: Deputy, events: Iterable[Event]) -> int:
        """
        Upserts deputy and a stream of events. Returns count processed.
        """
        rows = []
        for ev in events:
            rows.append(
                {
                    "deputy": deputy.model_dump(by_alias=False),
                    "event": ev.model_dump(by_alias=False),
                }
            )
        return int(self._execute_write_with_retry(_tx_upsert_event_rows, rows))

    def count_expenses(self, deputy_id: Optional[int] = None) -> int:
        with self._driver.session() as session:
            res = session.run(
                "MATCH (e:Expense) "
                + ("WHERE e.deputy_id = $deputy_id " if deputy_id is not None else "")
                + "RETURN count(e) AS c",
                deputy_id=deputy_id,
            )
            rec = res.single()
            return int(rec["c"]) if rec else 0


def _tx_upsert_deputy(tx: ManagedTransaction, deputy: dict) -> None:
    tx.run(
        """
        MERGE (d:Deputy {id: $id})
        SET d.nome = $nome,
            d.uf = $uf,
            d.partido = $partido,
            d.foto = $foto
        """,
        id=deputy["id"],
        nome=deputy.get("nome"),
        uf=deputy.get("sigla_uf"),
        partido=deputy.get("sigla_partido"),
        foto=deputy.get("url_foto"),
    )


def _tx_upsert_expense_rows(tx: ManagedTransaction, rows: list[dict]) -> int:
    """
    We batch via UNWIND for performance and determinism.
    Expense key: deputy_id|ano|mes|tipo|supplier_id|valor|documento|data_documento
    """
    tx.run(
        """
        UNWIND $rows AS row
        WITH row,
             row.deputy AS d,
             row.expense AS e,
             (
               toString(row.expense.deputy_id) + "|" +
               toString(row.expense.ano) + "|" +
               toString(row.expense.mes) + "|" +
               toString(row.expense.tipo) + "|" +
               toString(row.expense.supplier_id) + "|" +
               toString(row.expense.valor) + "|" +
               coalesce(toString(row.expense.documento), "") + "|" +
               coalesce(toString(row.expense.data_documento), "")
             ) AS key
        MERGE (dep:Deputy {id: d.id})
        SET dep.nome = d.nome,
            dep.uf = d.sigla_uf,
            dep.partido = d.sigla_partido,
            dep.foto = d.url_foto
        MERGE (sup:Supplier {id: e.supplier_id})
        SET sup.nome = e.supplier_nome
        MERGE (exp:Expense {key: key})
        SET exp.deputy_id = e.deputy_id,
            exp.ano = e.ano,
            exp.mes = e.mes,
            exp.tipo = e.tipo,
            exp.valor = e.valor,
            exp.documento = e.documento,
            exp.data_documento = e.data_documento,
            exp.descricao = e.descricao,
            exp.url_documento = e.url_documento
        MERGE (dep)-[:MADE_EXPENSE]->(exp)
        MERGE (exp)-[:PAID_TO]->(sup)
        """,
        rows=rows,
    )
    return len(rows)


def _tx_upsert_event_rows(tx: ManagedTransaction, rows: list[dict]) -> int:
    """
    Batch upsert for events + participation edge.
    """
    tx.run(
        """
        UNWIND $rows AS row
        WITH row, row.deputy AS d, row.event AS ev
        MERGE (dep:Deputy {id: d.id})
        SET dep.nome = d.nome,
            dep.uf = d.sigla_uf,
            dep.partido = d.sigla_partido,
            dep.foto = d.url_foto
        MERGE (e:Event {id: ev.id})
        SET e.descricao = ev.descricao,
            e.data_inicio = ev.data_inicio,
            e.data_fim = ev.data_fim,
            e.situacao = ev.situacao,
            e.descricao_tipo = ev.descricao_tipo,
            e.local_externo = ev.local_externo,
            e.url_registro = ev.url_registro,
            e.ano = ev.ano,
            e.mes = ev.mes
        MERGE (dep)-[:PARTICIPATED_IN]->(e)
        """,
        rows=rows,
    )
    return len(rows)


def _make_driver(cfg: Neo4jConfig):
    return GraphDatabase.driver(
        cfg.uri,
        auth=(cfg.user, cfg.password),
        max_connection_lifetime=cfg.max_connection_lifetime_s,
        liveness_check_timeout=cfg.liveness_check_timeout_s,
        connection_acquisition_timeout=cfg.connection_acquisition_timeout_s,
        max_connection_pool_size=cfg.max_connection_pool_size,
        max_transaction_retry_time=cfg.max_transaction_retry_time_s,
    )


