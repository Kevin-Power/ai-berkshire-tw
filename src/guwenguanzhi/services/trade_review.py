from decimal import ROUND_HALF_EVEN, Decimal

from guwenguanzhi.domain.models import TradeReview, TradeReviewRequest
from guwenguanzhi.services.market_brief import DISCLAIMER

MONEY = Decimal("0.01")
PERCENT = Decimal("0.0001")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_EVEN)


def review_trade(payload: TradeReviewRequest) -> TradeReview:
    if payload.exit_at <= payload.entry_at:
        raise ValueError("exit_at must be after entry_at")
    buy_notional = payload.entry_price * payload.quantity
    sell_notional = payload.exit_price * payload.quantity
    gross_pnl = sell_notional - buy_notional
    commission = (buy_notional + sell_notional) * payload.costs.commission_rate
    tax = sell_notional * payload.costs.tax_rate
    slippage = (
        (buy_notional + sell_notional) * payload.costs.slippage_bps / Decimal("10000")
    )
    net_pnl = gross_pnl - commission - tax - slippage
    gross_return = gross_pnl / buy_notional * Decimal(100)
    net_return = net_pnl / buy_notional * Decimal(100)
    holding_minutes = int((payload.exit_at - payload.entry_at).total_seconds() // 60)
    return TradeReview(
        symbol=payload.symbol,
        entry_at=payload.entry_at,
        exit_at=payload.exit_at,
        holding_minutes=holding_minutes,
        gross_pnl=_money(gross_pnl),
        commission=_money(commission),
        tax=_money(tax),
        slippage=_money(slippage),
        net_pnl=_money(net_pnl),
        gross_return_pct=gross_return.quantize(PERCENT, rounding=ROUND_HALF_EVEN),
        net_return_pct=net_return.quantize(PERCENT, rounding=ROUND_HALF_EVEN),
        cost_version=payload.costs.version,
        disclaimer=DISCLAIMER,
    )
