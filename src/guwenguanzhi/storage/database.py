import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, create_engine, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from guwenguanzhi.domain.models import (
    MarketBrief,
    StockResearch,
    Thesis,
    ThesisCreate,
    ThesisEvent,
    ThesisEventCreate,
    ThesisStatus,
)
from guwenguanzhi.evidence import canonical_json


class Base(DeclarativeBase):
    pass


class ResearchRunRecord(Base):
    __tablename__ = "research_runs"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(48), index=True)
    provider: Mapped[str] = mapped_column(String(48), index=True)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    envelope_json: Mapped[str] = mapped_column(Text)


class ThesisRecord(Base):
    __tablename__ = "theses"

    thesis_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), index=True)
    title: Mapped[str] = mapped_column(String(200))
    thesis_text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), index=True)
    created_at: Mapped[str] = mapped_column(String(48))
    updated_at: Mapped[str] = mapped_column(String(48), index=True)


class ThesisEventRecord(Base):
    __tablename__ = "thesis_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    thesis_id: Mapped[str] = mapped_column(ForeignKey("theses.thesis_id"), index=True)
    event_type: Mapped[str] = mapped_column(String(48))
    summary: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    observed_at: Mapped[str] = mapped_column(String(48), index=True)
    material: Mapped[bool] = mapped_column(Boolean)
    evidence_id: Mapped[str] = mapped_column(String(40), index=True)
    created_at: Mapped[str] = mapped_column(String(48))


class Database:
    def __init__(self, url: str) -> None:
        url = normalize_database_url(url)
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.engine = create_engine(url, pool_pre_ping=True, connect_args=connect_args)

    def create_schema(self) -> None:
        Base.metadata.create_all(self.engine)

    def ready(self) -> bool:
        with self.engine.connect() as connection:
            result: int = connection.execute(text("SELECT 1")).scalar_one()
            return result == 1


class RunRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def save_market_brief(self, brief: MarketBrief) -> None:
        self._save(
            brief.run_id,
            "market_brief",
            brief.provider,
            brief.as_of,
            brief.model_dump_json(),
        )

    def save_stock_research(self, research: StockResearch) -> None:
        self._save(
            research.run_id,
            f"stock_research:{research.symbol}",
            research.provider,
            research.as_of,
            research.model_dump_json(),
        )

    def _save(
        self,
        run_id: str,
        kind: str,
        provider: str,
        as_of: datetime,
        envelope_json: str,
    ) -> None:
        record = ResearchRunRecord(
            run_id=run_id,
            kind=kind,
            provider=provider,
            as_of=as_of,
            created_at=as_of,
            envelope_json=envelope_json,
        )
        with Session(self._database.engine) as session:
            session.merge(record)
            session.commit()

    def latest_market_brief(self) -> MarketBrief | None:
        statement = (
            select(ResearchRunRecord)
            .where(ResearchRunRecord.kind == "market_brief")
            .order_by(ResearchRunRecord.created_at.desc())
            .limit(1)
        )
        with Session(self._database.engine) as session:
            record = session.execute(statement).scalar_one_or_none()
        if record is None:
            return None
        return MarketBrief.model_validate(json.loads(record.envelope_json))

    def latest_stock_research(self, symbol: str) -> StockResearch | None:
        statement = (
            select(ResearchRunRecord)
            .where(ResearchRunRecord.kind == f"stock_research:{symbol}")
            .order_by(ResearchRunRecord.created_at.desc())
            .limit(1)
        )
        with Session(self._database.engine) as session:
            record = session.execute(statement).scalar_one_or_none()
        if record is None:
            return None
        return StockResearch.model_validate(json.loads(record.envelope_json))


def normalize_database_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    return url


class ThesisRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def create(self, payload: ThesisCreate) -> Thesis:
        now = datetime.now(ZoneInfo("Asia/Taipei"))
        seed = f"{payload.symbol}|{payload.title}|{now.isoformat()}"
        thesis_id = f"th_{hashlib.sha256(seed.encode()).hexdigest()[:20]}"
        record = ThesisRecord(
            thesis_id=thesis_id,
            symbol=payload.symbol,
            title=payload.title,
            thesis_text=payload.thesis_text,
            status=ThesisStatus.ACTIVE,
            created_at=now.isoformat(),
            updated_at=now.isoformat(),
        )
        with Session(self._database.engine) as session:
            session.add(record)
            session.commit()
        thesis = self.get(thesis_id)
        if thesis is None:
            raise RuntimeError("created thesis could not be reloaded")
        return thesis

    def list(self) -> tuple[Thesis, ...]:
        statement = select(ThesisRecord).order_by(ThesisRecord.updated_at.desc())
        with Session(self._database.engine) as session:
            records = session.execute(statement).scalars().all()
        return tuple(self._to_thesis(record, ()) for record in records)

    def get(self, thesis_id: str) -> Thesis | None:
        with Session(self._database.engine) as session:
            record = session.get(ThesisRecord, thesis_id)
            if record is None:
                return None
            statement = (
                select(ThesisEventRecord)
                .where(ThesisEventRecord.thesis_id == thesis_id)
                .order_by(ThesisEventRecord.observed_at.desc())
            )
            events = session.execute(statement).scalars().all()
        return self._to_thesis(record, tuple(self._to_event(item) for item in events))

    def add_event(self, thesis_id: str, payload: ThesisEventCreate) -> Thesis | None:
        now = datetime.now(ZoneInfo("Asia/Taipei"))
        evidence_payload = payload.model_dump(mode="json")
        payload_hash = hashlib.sha256(canonical_json(evidence_payload).encode()).hexdigest()
        evidence_id = f"ev_{payload_hash[:24]}"
        event_seed = f"{thesis_id}|{evidence_id}|{now.isoformat()}"
        event_id = f"te_{hashlib.sha256(event_seed.encode()).hexdigest()[:20]}"
        with Session(self._database.engine) as session:
            thesis = session.get(ThesisRecord, thesis_id)
            if thesis is None:
                return None
            session.add(
                ThesisEventRecord(
                    event_id=event_id,
                    thesis_id=thesis_id,
                    event_type=payload.event_type,
                    summary=payload.summary,
                    source_url=payload.source_url,
                    observed_at=payload.observed_at.isoformat(),
                    material=payload.material,
                    evidence_id=evidence_id,
                    created_at=now.isoformat(),
                )
            )
            if payload.material:
                thesis.status = (
                    ThesisStatus.INVALIDATED
                    if payload.event_type == "invalidation"
                    else ThesisStatus.CHANGED
                )
            thesis.updated_at = now.isoformat()
            session.commit()
        return self.get(thesis_id)

    @staticmethod
    def _to_thesis(record: ThesisRecord, events: tuple[ThesisEvent, ...]) -> Thesis:
        return Thesis(
            thesis_id=record.thesis_id,
            symbol=record.symbol,
            title=record.title,
            thesis_text=record.thesis_text,
            status=ThesisStatus(record.status),
            created_at=datetime.fromisoformat(record.created_at),
            updated_at=datetime.fromisoformat(record.updated_at),
            events=events,
        )

    @staticmethod
    def _to_event(record: ThesisEventRecord) -> ThesisEvent:
        return ThesisEvent(
            event_id=record.event_id,
            thesis_id=record.thesis_id,
            event_type=record.event_type,
            summary=record.summary,
            source_url=record.source_url,
            observed_at=datetime.fromisoformat(record.observed_at),
            material=record.material,
            evidence_id=record.evidence_id,
            created_at=datetime.fromisoformat(record.created_at),
        )
