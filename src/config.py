"""Configuration centralisée du projet FinRisk Analytics."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Paramètres de configuration chargés depuis l'environnement."""

    base_dir: Path = BASE_DIR
    data_raw_dir: Path = BASE_DIR / "data" / "raw"
    data_processed_dir: Path = BASE_DIR / "data" / "processed"
    docs_dir: Path = BASE_DIR / "docs"
    models_dir: Path = BASE_DIR / "data" / "models"

    # Mode de stockage : "hybrid" (PostgreSQL + MongoDB) ou "local" (SQLite + JSONL fallback)
    storage_mode: str = os.getenv("STORAGE_MODE", "auto")

    postgres_host: str = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db: str = os.getenv("POSTGRES_DB", "finrisk_db")
    postgres_user: str = os.getenv("POSTGRES_USER", "finrisk_user")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", "changeme_strong_password")

    mongo_uri: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    mongo_db: str = os.getenv("MONGO_DB", "finrisk_datalake")

    sqlite_path: Path = BASE_DIR / "data" / "processed" / "finrisk_local.db"
    nosql_local_dir: Path = BASE_DIR / "data" / "processed" / "nosql_lake"

    rgpd_hash_salt: str = os.getenv("RGPD_HASH_SALT", "finrisk_dev_salt_change_in_prod")
    api_secret_key: str = os.getenv("API_SECRET_KEY", "finrisk_dev_api_key")

    @property
    def postgres_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
