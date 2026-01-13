from __future__ import annotations

from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    camara_api_base_url: str
    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str
    ingest_api_key: str
    # Neo4j driver tuning (seconds unless noted)
    neo4j_max_connection_lifetime_s: int
    neo4j_liveness_check_timeout_s: int
    neo4j_connection_acquisition_timeout_s: int
    neo4j_max_connection_pool_size: int
    neo4j_max_transaction_retry_time_s: int
    neo4j_write_retries: int


def load_settings() -> Settings:
    """
    Loads configuration from environment variables.
    If a local `.env` exists, python-dotenv will load it.
    """
    load_dotenv(override=False)

    camara_api_base_url = os.getenv("CAMARA_API_BASE_URL", "https://dadosabertos.camara.leg.br/api/v2")
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "password")

    # Defaults tuned for long-running ingestion against managed Neo4j (Aura) / LBs.
    neo4j_max_connection_lifetime_s = int(os.getenv("NEO4J_MAX_CONNECTION_LIFETIME_S", "300"))
    neo4j_liveness_check_timeout_s = int(os.getenv("NEO4J_LIVENESS_CHECK_TIMEOUT_S", "300"))
    neo4j_connection_acquisition_timeout_s = int(os.getenv("NEO4J_CONNECTION_ACQUISITION_TIMEOUT_S", "30"))
    neo4j_max_connection_pool_size = int(os.getenv("NEO4J_MAX_CONNECTION_POOL_SIZE", "50"))
    neo4j_max_transaction_retry_time_s = int(os.getenv("NEO4J_MAX_TRANSACTION_RETRY_TIME_S", "60"))
    neo4j_write_retries = int(os.getenv("NEO4J_WRITE_RETRIES", "5"))
    ingest_api_key = os.getenv("INGEST_API_KEY", "").strip()

    return Settings(
        camara_api_base_url=camara_api_base_url.rstrip("/"),
        neo4j_uri=neo4j_uri,
        neo4j_user=neo4j_user,
        neo4j_password=neo4j_password,
        ingest_api_key=ingest_api_key,
        neo4j_max_connection_lifetime_s=neo4j_max_connection_lifetime_s,
        neo4j_liveness_check_timeout_s=neo4j_liveness_check_timeout_s,
        neo4j_connection_acquisition_timeout_s=neo4j_connection_acquisition_timeout_s,
        neo4j_max_connection_pool_size=neo4j_max_connection_pool_size,
        neo4j_max_transaction_retry_time_s=neo4j_max_transaction_retry_time_s,
        neo4j_write_retries=neo4j_write_retries,
    )


