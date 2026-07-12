from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import httpx
import pytest

from guwenguanzhi.providers.base import ProviderError
from guwenguanzhi.providers.twse import TwseMarketDataProvider


def test_twse_row_is_normalized() -> None:
    provider = TwseMarketDataProvider(timeout_seconds=1, user_agent="test")
    quote = provider._parse_row(
        {
            "Code": "2330",
            "Date": "1150708",
            "Name": "台積電",
            "TradeVolume": "31,240,000",
            "TradeValue": "32,489,600,000",
            "OpeningPrice": "1025.00",
            "HighestPrice": "1045.00",
            "LowestPrice": "1020.00",
            "ClosingPrice": "1040.00",
            "Change": "18.00",
        },
        date(2026, 7, 8),
        datetime(2026, 7, 8, 13, 30, tzinfo=ZoneInfo("Asia/Taipei")),
    )

    assert quote is not None
    assert quote.symbol == "2330"
    assert quote.close == Decimal("1040.00")
    assert quote.volume == 31_240_000


def test_twse_invalid_row_is_skipped() -> None:
    provider = TwseMarketDataProvider(timeout_seconds=1, user_agent="test")
    observed = datetime(2026, 7, 8, 13, 30, tzinfo=ZoneInfo("Asia/Taipei"))
    assert provider._parse_row({"Code": "2330"}, date(2026, 7, 8), observed) is None
    assert provider._decimal("not-a-number") is None
    assert provider._integer("not-a-number") == 0


def test_roc_date_is_parsed_without_using_server_date() -> None:
    assert TwseMarketDataProvider._parse_roc_date("1150709") == date(2026, 7, 9)
    assert TwseMarketDataProvider._parse_roc_date("bad") is None
    assert TwseMarketDataProvider._parse_roc_date("1150230") is None


async def test_twse_latest_endpoint_uses_payload_trading_date() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == TwseMarketDataProvider.source_url
        return httpx.Response(
            200,
            json=[
                {
                    "Date": "1150709",
                    "Code": "2330",
                    "Name": "台積電",
                    "TradeVolume": "1000",
                    "ClosingPrice": "1040",
                    "Change": "18",
                },
                {
                    "Date": "1150709",
                    "Code": "0050",
                    "Name": "元大台灣50",
                    "TradeVolume": "2000",
                    "ClosingPrice": "55",
                    "Change": "1",
                },
            ],
        )

    provider = TwseMarketDataProvider(
        timeout_seconds=1,
        user_agent="test",
        transport=httpx.MockTransport(handler),
    )
    quotes = await provider.daily_quotes(date(2026, 7, 9))

    assert len(quotes) == 1
    assert quotes[0].trading_date == date(2026, 7, 9)
    with pytest.raises(ProviderError, match="not requested date"):
        await provider.daily_quotes(date(2026, 7, 8))
