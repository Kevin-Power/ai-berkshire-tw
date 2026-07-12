from datetime import date

import pytest

from guwenguanzhi.providers.base import ProviderError
from guwenguanzhi.providers.composite import CompositeMarketDataProvider
from guwenguanzhi.providers.demo import DemoMarketDataProvider


class FailingProvider:
    name = "failing"

    async def daily_quotes(self, as_of: date | None = None) -> tuple[()]:
        raise ProviderError("fixture outage")


async def test_composite_rejects_silent_partial_data() -> None:
    provider = CompositeMarketDataProvider(DemoMarketDataProvider(), FailingProvider())

    with pytest.raises(ProviderError, match=r"incomplete.*fixture outage"):
        await provider.daily_quotes()


def test_composite_requires_at_least_one_provider() -> None:
    with pytest.raises(ValueError, match="at least one"):
        CompositeMarketDataProvider()
