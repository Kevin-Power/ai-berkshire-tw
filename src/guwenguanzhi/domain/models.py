from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Market(StrEnum):
    TWSE = "TWSE"
    TPEX = "TPEX"


class DecisionOutcome(StrEnum):
    RESEARCH = "research"
    WATCH = "watch"
    PASS = "pass"
    GRAY_AREA = "gray_area"


class ThesisStatus(StrEnum):
    ACTIVE = "active"
    CHANGED = "changed"
    INVALIDATED = "invalidated"
    ARCHIVED = "archived"


class Evidence(FrozenModel):
    evidence_id: str = Field(pattern=r"^ev_[0-9a-f]{24}$")
    kind: str
    subject: str
    observed_at: datetime
    available_at: datetime
    provider: str
    source_url: str
    payload_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    schema_version: str = "1.0"
    confidence: Decimal = Field(default=Decimal("1"), ge=0, le=1)

    @field_validator("observed_at", "available_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamps must be timezone-aware")
        return value


class MarketQuote(FrozenModel):
    market: Market
    symbol: str = Field(pattern=r"^[0-9A-Z]{2,12}$")
    name: str
    trading_date: date
    observed_at: datetime
    open: Decimal | None = None
    high: Decimal | None = None
    low: Decimal | None = None
    close: Decimal
    change: Decimal | None = None
    volume: int = Field(ge=0)
    trade_value: Decimal | None = Field(default=None, ge=0)
    provider: str
    source_url: str

    @field_validator("observed_at")
    @classmethod
    def quote_requires_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware")
        return value


class SecurityStatus(FrozenModel):
    market: Market
    symbol: str
    as_of: date
    attention: bool
    disposition: bool
    day_trade_eligible: bool
    sell_first_suspended: bool
    provider: str
    source_urls: tuple[str, ...]


class MarketLeader(FrozenModel):
    symbol: str
    name: str
    close: Decimal
    change: Decimal | None
    volume: int
    evidence_id: str


class MarketBrief(FrozenModel):
    schema_version: str = "1.0"
    run_id: str
    as_of: datetime
    provider: str
    market_date: date
    securities: int
    advancers: int
    decliners: int
    unchanged: int
    total_volume: int
    leaders: tuple[MarketLeader, ...]
    evidence: tuple[Evidence, ...]
    data_gaps: tuple[str, ...] = ()
    disclaimer: str


class ResearchRun(FrozenModel):
    run_id: str
    kind: str
    requested_at: datetime
    as_of: datetime
    provider: str
    status: str
    envelope: dict[str, object]


class AgentFinding(FrozenModel):
    agent: str
    status: str
    claim: str
    supporting_evidence_ids: tuple[str, ...]
    contradicting_evidence_ids: tuple[str, ...] = ()
    confidence: Decimal = Field(ge=0, le=1)


class ResearchDecision(FrozenModel):
    outcome: DecisionOutcome
    time_horizon: str
    rationale: str
    supporting_evidence_ids: tuple[str, ...]
    contradicting_evidence_ids: tuple[str, ...] = ()
    hard_blocks: tuple[str, ...] = ()
    data_gaps: tuple[str, ...] = ()
    confidence: Decimal = Field(ge=0, le=1)
    rule_version: str


class StockResearch(FrozenModel):
    schema_version: str = "1.0"
    run_id: str
    as_of: datetime
    provider: str
    symbol: str
    name: str
    market: Market
    quote: MarketQuote
    evidence: tuple[Evidence, ...]
    findings: tuple[AgentFinding, ...]
    decision: ResearchDecision
    disclaimer: str


class ThesisCreate(FrozenModel):
    symbol: str = Field(pattern=r"^[0-9A-Z]{2,12}$")
    title: str = Field(min_length=3, max_length=200)
    thesis_text: str = Field(min_length=10, max_length=10_000)


class ThesisEventCreate(FrozenModel):
    event_type: str = Field(min_length=2, max_length=48)
    summary: str = Field(min_length=3, max_length=2_000)
    source_url: str = Field(min_length=5, max_length=2_000)
    observed_at: datetime
    material: bool = False

    @field_validator("observed_at")
    @classmethod
    def event_requires_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware")
        return value


class ThesisEvent(FrozenModel):
    event_id: str
    thesis_id: str
    event_type: str
    summary: str
    source_url: str
    observed_at: datetime
    material: bool
    evidence_id: str
    created_at: datetime


class Thesis(FrozenModel):
    thesis_id: str
    symbol: str
    title: str
    thesis_text: str
    status: ThesisStatus
    created_at: datetime
    updated_at: datetime
    events: tuple[ThesisEvent, ...] = ()


class CostAssumptions(FrozenModel):
    commission_rate: Decimal = Field(ge=0, le=Decimal("0.05"))
    tax_rate: Decimal = Field(ge=0, le=Decimal("0.05"))
    slippage_bps: Decimal = Field(ge=0, le=Decimal("1000"))
    version: str = Field(min_length=1, max_length=64)


class TradeReviewRequest(FrozenModel):
    symbol: str = Field(pattern=r"^[0-9A-Z]{2,12}$")
    entry_at: datetime
    exit_at: datetime
    entry_price: Decimal = Field(gt=0)
    exit_price: Decimal = Field(gt=0)
    quantity: int = Field(gt=0)
    costs: CostAssumptions

    @field_validator("entry_at", "exit_at")
    @classmethod
    def trade_timestamps_require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("trade timestamps must be timezone-aware")
        return value


class TradeReview(FrozenModel):
    schema_version: str = "1.0"
    symbol: str
    entry_at: datetime
    exit_at: datetime
    holding_minutes: int
    gross_pnl: Decimal
    commission: Decimal
    tax: Decimal
    slippage: Decimal
    net_pnl: Decimal
    gross_return_pct: Decimal
    net_return_pct: Decimal
    cost_version: str
    disclaimer: str
