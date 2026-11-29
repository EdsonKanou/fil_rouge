"""Couche de stockage hybride SQL (PostgreSQL/SQLite) + NoSQL (MongoDB/JSONL)."""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.config import settings

logger = logging.getLogger(__name__)


class HybridStorage:
    """Gère la persistance hybride SQL (données structurées) + NoSQL (logs, payloads, alertes)."""

    def __init__(self, force_local: bool = False) -> None:
        self.mode = "local"
        self.engine: Engine
        self.mongo_client: MongoClient | None = None
        self.mongo_db: Any = None

        if (
            not force_local
            and settings.storage_mode in ("auto", "hybrid")
            and self._try_connect_hybrid()
        ):
            self.mode = "hybrid (PostgreSQL + MongoDB)"
            return

        self._init_local_fallback()

    def _try_connect_hybrid(self) -> bool:
        """Tente de se connecter à PostgreSQL et MongoDB."""
        try:
            engine = create_engine(settings.postgres_url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            mongo_client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=2000)
            mongo_client.admin.command("ping")

            self.engine = engine
            self.mongo_client = mongo_client
            self.mongo_db = mongo_client[settings.mongo_db]
            return True
        except (SQLAlchemyError, PyMongoError, OSError, ImportError) as exc:
            logger.info("PostgreSQL/MongoDB non disponibles (%s) -> bascule en mode local.", exc)
            return False

    def _init_local_fallback(self) -> None:
        """Initialise SQLite + Data Lake JSONL local pour exécution autonome."""
        settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        settings.nosql_local_dir.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{settings.sqlite_path}")
        self.mode = "local (SQLite + JSONL Data Lake)"

    def save_dataframe(self, df: pd.DataFrame, table_name: str, if_exists: str = "replace") -> int:
        """Écrit un DataFrame structuré dans la base SQL."""
        df.to_sql(table_name, self.engine, if_exists=if_exists, index=False)
        return len(df)

    def read_table(self, table_name: str) -> pd.DataFrame:
        """Lit une table structurée depuis la base SQL."""
        df = pd.read_sql_table(table_name, self.engine)
        df.columns = [str(c) for c in df.columns]
        return df

    def insert_nosql_documents(self, collection: str, documents: list[dict[str, Any]]) -> int:
        """Insère des documents semi-structurés dans MongoDB ou le Data Lake JSONL."""
        if not documents:
            return 0

        enriched = [
            {**doc, "_ingested_at": doc.get("_ingested_at", datetime.now(UTC).isoformat())}
            for doc in documents
        ]

        if self.mongo_db is not None:
            self.mongo_db[collection].insert_many(enriched)
        else:
            target = Path(settings.nosql_local_dir) / f"{collection}.jsonl"
            with target.open("a", encoding="utf-8") as fh:
                for doc in enriched:
                    fh.write(json.dumps(doc, default=str, ensure_ascii=False) + "\n")
        return len(enriched)

    def read_nosql_documents(self, collection: str, limit: int = 50) -> list[dict[str, Any]]:
        """Lit les derniers documents d'une collection NoSQL."""
        if self.mongo_db is not None:
            cursor = self.mongo_db[collection].find({}, {"_id": 0}).sort("_ingested_at", -1).limit(limit)
            return list(cursor)

        target = Path(settings.nosql_local_dir) / f"{collection}.jsonl"
        if not target.exists():
            return []
        lines = target.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines[-limit:]][::-1]

    def close(self) -> None:
        """Ferme les connexions ouvertes."""
        self.engine.dispose()
        if self.mongo_client is not None:
            self.mongo_client.close()
