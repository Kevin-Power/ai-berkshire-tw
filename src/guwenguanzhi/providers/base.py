from datetime import date
from typing import Protocol

from guwenguanzhi.domain.models import Market, MarketQuote, SecurityStatus


class ProviderError(RuntimeError):
    """An external provider failed in a classified, user-safe way."""


class SymbolNotFoundError(ProviderError):
    """The requested security is not present in an otherwise valid dataset."""


class MarketDataProvider(Protocol):
    name: str

    async def daily_quotes(self, as_of: date | None = None) -> tuple[MarketQuote, ...]: ...


class SecurityStatusProvider(Protocol):
    name: str

    async def security_status(self, symbol: str, market: Market) -> SecurityStatus: ...
