from datetime import date
from decimal import Decimal

import httpx

from guwenguanzhi.domain.models import Market
from guwenguanzhi.providers.tpex import TpexMarketDataProvider


async def test_tpex_latest_endpoint_is_normalized() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == TpexMarketDataProvider.source_url
        return httpx.Response(
            200,
            json=[
                {
                    "Date": "1150709",
                    "SecuritiesCompanyCode": "6488",
                    "CompanyName": "環球晶",
                    "Close": "410.00",
                    "Change": "+8.50",
                    "Open": "402.00",
                    "High": "412.00",
                    "Low": "400.00",
                    "TradingShares": "1,234,000",
                    "TransactionAmount": "505,940,000",
                },
                {
                    "Date": "1150709",
                    "SecuritiesCompanyCode": "006201",
                    "CompanyName": "ETF",
                    "Close": "50",
                },
            ],
        )

    provider = TpexMarketDataProvider(
        timeout_seconds=1,
        user_agent="test",
        transport=httpx.MockTransport(handler),
    )
    quotes = await provider.daily_quotes(date(2026, 7, 9))

    assert len(quotes) == 1
    assert quotes[0].market == Market.TPEX
    assert quotes[0].symbol == "6488"
    assert quotes[0].change == Decimal("8.50")
    assert quotes[0].volume == 1_234_000
