from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from guwenguanzhi.domain.models import DecisionOutcome, Market, MarketQuote, SecurityStatus
from guwenguanzhi.providers.base import ProviderError
from guwenguanzhi.providers.demo import DemoMarketDataProvider
from guwenguanzhi.services.stock_research import StockResearchService


class FixedProvider:
    name = "fixed"

    def __init__(self, *quotes: MarketQuote) -> None:
        self.quotes = quotes

    async def daily_quotes(self, as_of: date | None = None) -> tuple[MarketQuote, ...]:
        return self.quotes


class DispositionProvider:
    name = "risk-fixture"

    async def security_status(self, symbol: str, market: Market) -> SecurityStatus:
        return SecurityStatus(
            market=market,
            symbol=symbol,
            as_of=date(2026, 7, 8),
            attention=True,
            disposition=True,
            day_trade_eligible=False,
            sell_first_suspended=True,
            provider=self.name,
            source_urls=("fixture://risk",),
        )


def quote(symbol: str, *, change: Decimal | None, volume: int) -> MarketQuote:
    return MarketQuote(
        market=Market.TWSE,
        symbol=symbol,
        name=f"測試{symbol}",
        trading_date=date(2026, 7, 8),
        observed_at=datetime(2026, 7, 8, 13, 30, tzinfo=ZoneInfo("Asia/Taipei")),
        close=Decimal("100"),
        change=change,
        volume=volume,
        provider="fixed",
        source_url="fixture://quote",
    )


async def test_demo_stock_research_is_not_a_buy_signal() -> None:
    research = await StockResearchService(DemoMarketDataProvider()).build(
        "2330", date(2026, 7, 8)
    )

    assert research.decision.outcome == DecisionOutcome.RESEARCH
    assert "尚非買進訊號" in research.decision.rationale
    assert len(research.findings) == 2


async def test_zero_volume_is_a_hard_pass() -> None:
    research = await StockResearchService(
        FixedProvider(quote("9999", change=Decimal(0), volume=0))
    ).build(
        "9999",
    )
    assert research.decision.outcome == DecisionOutcome.PASS
    assert research.decision.hard_blocks == ("zero_volume",)


async def test_missing_change_is_gray_area() -> None:
    research = await StockResearchService(
        FixedProvider(quote("9998", change=None, volume=1000))
    ).build("9998")
    assert research.decision.outcome == DecisionOutcome.GRAY_AREA


async def test_unknown_symbol_is_explicit() -> None:
    with pytest.raises(ProviderError, match="was not found"):
        await StockResearchService(DemoMarketDataProvider()).build("9999")


async def test_disposition_stock_is_hard_blocked() -> None:
    research = await StockResearchService(
        FixedProvider(quote("9997", change=Decimal("2"), volume=1000)),
        DispositionProvider(),
    ).build("9997")

    assert research.decision.outcome == DecisionOutcome.PASS
    assert research.decision.hard_blocks == ("disposition_stock",)
    assert len(research.evidence) == 2
