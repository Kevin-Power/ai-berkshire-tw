from datetime import date

from guwenguanzhi.domain.models import MarketQuote
from guwenguanzhi.providers.base import MarketDataProvider, ProviderError


class CompositeMarketDataProvider:
    def __init__(self, *providers: MarketDataProvider) -> None:
        if not providers:
            raise ValueError("at least one provider is required")
        self._providers = providers
        self.name = "+".join(provider.name for provider in providers)

    async def daily_quotes(self, as_of: date | None = None) -> tuple[MarketQuote, ...]:
        rows: list[MarketQuote] = []
        failures: list[str] = []
        for provider in self._providers:
            try:
                rows.extend(await provider.daily_quotes(as_of))
            except ProviderError as exc:
                failures.append(f"{provider.name}: {exc}")
        if failures:
            raise ProviderError(f"composite market data is incomplete: {'; '.join(failures)}")
        if not rows:
            raise ProviderError("no provider returned data")
        latest_date = max(row.trading_date for row in rows)
        return tuple(row for row in rows if row.trading_date == latest_date)
