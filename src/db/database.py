import json
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, Generator, List, Optional

from sqlalchemy import Column, DateTime, String, Text, create_engine, select, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from src.config import settings

Base = declarative_base()


class AppRecord(Base):
    __tablename__ = "app_records"

    record_id = Column(String(64), primary_key=True)
    kind = Column(String(80), index=True, nullable=False)
    external_id = Column(String(128), index=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    payload_json = Column(Text, nullable=False)


class Database:
    """Small SQL persistence layer, PostgreSQL-ready with SQLite fallback.

    This does not replace Qdrant. Qdrant remains the vector store. This database
    is for business/application records: projects, traces, reviews, reports,
    audit events, prompt versions, experiments and dashboard state.
    """

    def __init__(self) -> None:
        self.url = getattr(settings, "database_url", "") or "sqlite:///data/app.db"
        connect_args = {"check_same_thread": False} if self.url.startswith("sqlite") else {}
        self.engine = create_engine(self.url, future=True, connect_args=connect_args)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False, future=True)

    def init(self) -> None:
        Base.metadata.create_all(bind=self.engine)

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        db = self.SessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def status(self) -> Dict[str, Any]:
        try:
            self.init()
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            with self.session() as db:
                total = db.query(AppRecord).count()
            return {
                "status": "ok",
                "url_type": self._url_type(),
                "postgres_ready": True,
                "record_count": total,
            }
        except Exception as exc:
            return {"status": "error", "url_type": self._url_type(), "error": str(exc)}

    def upsert_record(self, kind: str, payload: Dict[str, Any], external_id: Optional[str] = None) -> Dict[str, Any]:
        self.init()
        now = datetime.utcnow()
        record_id = external_id or payload.get("id") or payload.get("run_id") or payload.get("project_id") or payload.get("review_id") or str(uuid.uuid4())
        with self.session() as db:
            record = db.get(AppRecord, record_id)
            if record is None:
                record = AppRecord(
                    record_id=record_id,
                    kind=kind,
                    external_id=external_id,
                    created_at=now,
                    updated_at=now,
                    payload_json=json.dumps(payload, ensure_ascii=False, default=str),
                )
                db.add(record)
            else:
                record.kind = kind
                record.external_id = external_id
                record.updated_at = now
                record.payload_json = json.dumps(payload, ensure_ascii=False, default=str)
        return {"record_id": record_id, "kind": kind, "external_id": external_id}

    def list_records(self, kind: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        self.init()
        with self.session() as db:
            query = select(AppRecord)
            if kind:
                query = query.where(AppRecord.kind == kind)
            query = query.order_by(AppRecord.updated_at.desc()).limit(limit)
            rows = db.execute(query).scalars().all()
            return [self._row_to_dict(row) for row in rows]

    def get_record(self, record_id: str) -> Optional[Dict[str, Any]]:
        self.init()
        with self.session() as db:
            row = db.get(AppRecord, record_id)
            return self._row_to_dict(row) if row else None


    def delete_record(self, record_id: str) -> bool:
        self.init()
        with self.session() as db:
            row = db.get(AppRecord, record_id)
            if row is None:
                return False
            db.delete(row)
            return True

    def list_payloads(self, kind: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        return [item.get("payload", {}) for item in self.list_records(kind=kind, limit=limit)]

    def _row_to_dict(self, row: AppRecord) -> Dict[str, Any]:
        payload = json.loads(row.payload_json or "{}")
        return {
            "record_id": row.record_id,
            "kind": row.kind,
            "external_id": row.external_id,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
            "payload": payload,
        }

    def _url_type(self) -> str:
        if self.url.startswith("postgresql") or self.url.startswith("postgres"):
            return "postgresql"
        if self.url.startswith("sqlite"):
            return "sqlite"
        return self.url.split(":", 1)[0]


database = Database()
