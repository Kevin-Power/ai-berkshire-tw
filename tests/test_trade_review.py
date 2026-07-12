from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from guwenguanzhi.domain.models import CostAssumptions, TradeReviewRequest
from guwenguanzhi.services.trade_review import review_trade


def request(exit_price: str = "101") -> TradeReviewRequest:
    zone = ZoneInfo("Asia/Taipei")
    return TradeReviewRequest(
        symbol="2330",
        entry_at=datetime(2026, 7, 13, 9, 5, tzinfo=zone),
        exit_at=datetime(2026, 7, 13, 13, 20, tzinfo=zone),
        entry_price=Decimal("100"),
        exit_price=Decimal(exit_price),
        quantity=1000,
        costs=CostAssumptions(
            commission_rate=Decimal("0.001425"),
            tax_rate=Decimal("0.003"),
            slippage_bps=Decimal("5"),
            version="user-assumption-2026-07",
        ),
    )


def test_review_separates_gross_and_net() -> None:
    review = review_trade(request())

    assert review.gross_pnl == Decimal("1000.00")
    assert review.commission == Decimal("286.42")
    assert review.tax == Decimal("303.00")
    assert review.slippage == Decimal("100.50")
    assert review.net_pnl == Decimal("310.08")
    assert review.gross_return_pct == Decimal("1.0000")
    assert review.net_return_pct == Decimal("0.3101")
    assert review.holding_minutes == 255


def test_exit_must_follow_entry() -> None:
    payload = request().model_copy(update={"exit_at": request().entry_at})
    with pytest.raises(ValueError, match="exit_at must be after"):
        review_trade(payload)
