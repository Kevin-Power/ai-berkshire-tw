import re
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from guwenguanzhi.domain.models import Market, MarketQuote
from guwenguanzhi.providers.base import ProviderError


class TpexMarketDataProvider:
    name = "tpex"
    source_url = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"

    def __init__(
        self,
        *,
        timeout_seconds: float,
        user_agent: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._timeout = timeout_seconds
        self._headers = {"User-Agent": user_agent, "Accept": "application/json"}
        self._transport = transport

    async def daily_quotes(self, as_of: date | None = None) -> tuple[MarketQuote, ...]:
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                headers=self._headers,
                transport=self._transport,
            ) as client:
                response = await client.get(self.source_url)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderError(f"TPEx request failed: {type(exc).__name__}") from exc
        if not isinstance(payload, list):
            raise ProviderError("TPEx schema drift: expected a list")
        dates = {
            parsed
            for row in payload
            if isinstance(row, dict)
            if (parsed := self._parse_roc_date(row.get("Date"))) is not None
        }
        if not dates:
            raise ProviderError("TPEx schema drift: no valid trading date")
        trading_date = max(dates)
        if as_of is not None and as_of != trading_date:
            raise ProviderError(
                f"TPEx latest endpoint contains {trading_date}, not requested date {as_of}"
            )
        observed_at = datetime.combine(trading_date, time(13, 30), ZoneInfo("Asia/Taipei"))
        quotes = [self._parse_row(row, trading_date, observed_at) for row in payload]
        valid = tuple(quote for quote in quotes if quote is not None)
        if not valid:
            raise ProviderError("TPEx returned no parseable stock quotes")
        return valid

    def _parse_row(
        self,
        row: Any,
        trading_date: date,
        observed_at: datetime,
    ) -> MarketQuote | None:
        if not isinstance(row, dict):
            return None
        symbol = str(row.get("SecuritiesCompanyCode", "")).strip()
        name = str(row.get("CompanyName", "")).strip()
        close = self._decimal(row.get("Close"))
        valid_symbol = bool(re.fullmatch(r"\d{4}", symbol)) and not symbol.startswith("00")
        if not valid_symbol or not name or close is None:
            return None
        return MarketQuote(
            market=Market.TPEX,
            symbol=symbol,
            name=name,
            trading_date=trading_date,
            observed_at=observed_at,
            open=self._decimal(row.get("Open")),
            high=self._decimal(row.get("High")),
            low=self._decimal(row.get("Low")),
            close=close,
            change=self._decimal(row.get("Change")),
            volume=self._integer(row.get("TradingShares")),
            trade_value=self._decimal(row.get("TransactionAmount")),
            provider=self.name,
            source_url=self.source_url,
        )

    @staticmethod
    def _decimal(value: Any) -> Decimal | None:
        if value in (None, "", "---", "--"):
            return None
        try:
            return Decimal(str(value).replace(",", "").replace("+", ""))
        except InvalidOperation:
            return None

    @staticmethod
    def _integer(value: Any) -> int:
        try:
            return max(0, int(str(value or "0").replace(",", "")))
        except ValueError:
            return 0

    @staticmethod
    def _parse_roc_date(value: Any) -> date | None:
        raw = str(value or "")
        if not re.fullmatch(r"\d{7}", raw):
            return None
        try:
            return date(int(raw[:3]) + 1911, int(raw[3:5]), int(raw[5:7]))
        except ValueError:
            return None
