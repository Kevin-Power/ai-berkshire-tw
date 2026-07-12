from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from guwenguanzhi.domain.models import Market, MarketQuote


class DemoMarketDataProvider:
    name = "demo"
    source_url = "demo://taiwan-market/2026-07-08"

    async def daily_quotes(self, as_of: date | None = None) -> tuple[MarketQuote, ...]:
        trading_date = as_of or date(2026, 7, 8)
        observed_at = datetime.combine(
            trading_date,
            datetime.strptime("13:30", "%H:%M").time(),
            tzinfo=ZoneInfo("Asia/Taipei"),
        )
        rows = (
            ("2330", "台積電", "1040", "18", 31_240_000),
            ("2317", "鴻海", "224", "-2", 52_100_000),
            ("2454", "聯發科", "1455", "25", 8_920_000),
            ("2881", "富邦金", "92.5", "0", 17_420_000),
        )
        return tuple(
            MarketQuote(
                market=Market.TWSE,
                symbol=symbol,
                name=name,
                trading_date=trading_date,
                observed_at=observed_at,
                close=Decimal(close),
                change=Decimal(change),
                volume=volume,
                provider=self.name,
                source_url=self.source_url,
            )
            for symbol, name, close, change, volume in rows
        )
