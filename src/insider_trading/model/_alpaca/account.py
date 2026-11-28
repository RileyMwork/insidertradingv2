from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from alpaca.trading.models import TradeAccount


@dataclass(frozen=True)
class Account:
    id: UUID
    account_number: str
    status: str
    crypto_status: str
    crypto_tier: int | None
    currency: str | None
    buying_power: Decimal
    effective_buying_power: Decimal
    regt_buying_power: Decimal
    non_marginable_buying_power: Decimal
    cash: Decimal
    accrued_fees: Decimal
    pending_transfer_out: Decimal | None
    pending_transfer_in: Decimal | None
    trading_blocked: bool | None
    transfers_blocked: bool | None
    account_blocked: bool | None
    created_at: datetime | None
    trade_suspended_by_user: bool | None
    multiplier: Decimal
    shorting_enabled: bool | None
    equity: Decimal
    last_equity: Decimal
    long_market_value: Decimal
    short_market_value: Decimal
    position_market_value: Decimal
    initial_margin: Decimal
    maintenance_margin: Decimal
    last_maintenance_margin: Decimal
    sma: Decimal
    options_buying_power: Decimal
    options_approved_level: int | None
    options_trading_level: int | None
    balance_asof: date | None
    intraday_adjustments: Decimal
    pending_reg_taf_fees: Decimal

    @classmethod
    def from_alpaca(cls, account: TradeAccount) -> "Account":
        return cls(
            id=account.id,
            account_number=account.account_number,
            status=str(account.status),
            crypto_status=str(account.crypto_status),
            crypto_tier=account.crypto_tier,
            currency=account.currency,
            buying_power=Decimal(str(account.buying_power)),
            effective_buying_power=Decimal(str(account.effective_buying_power)),
            regt_buying_power=Decimal(str(account.regt_buying_power)),
            non_marginable_buying_power=Decimal(str(account.non_marginable_buying_power)),
            cash=Decimal(str(account.cash)),
            accrued_fees=Decimal(str(account.accrued_fees)),
            pending_transfer_out=(
                Decimal(str(account.pending_transfer_out))
                if account.pending_transfer_out is not None
                else None
            ),
            pending_transfer_in=(
                Decimal(str(account.pending_transfer_in))
                if account.pending_transfer_in is not None
                else None
            ),
            trading_blocked=account.trading_blocked,
            transfers_blocked=account.transfers_blocked,
            account_blocked=account.account_blocked,
            created_at=account.created_at,
            trade_suspended_by_user=account.trade_suspended_by_user,
            multiplier=Decimal(str(account.multiplier)),
            shorting_enabled=account.shorting_enabled,
            equity=Decimal(str(account.equity)),
            last_equity=Decimal(str(account.last_equity)),
            long_market_value=Decimal(str(account.long_market_value)),
            short_market_value=Decimal(str(account.short_market_value)),
            position_market_value=Decimal(str(account.position_market_value)),
            initial_margin=Decimal(str(account.initial_margin)),
            maintenance_margin=Decimal(str(account.maintenance_margin)),
            last_maintenance_margin=Decimal(str(account.last_maintenance_margin)),
            sma=Decimal(str(account.sma)),
            options_buying_power=Decimal(str(account.options_buying_power)),
            options_approved_level=account.options_approved_level,
            options_trading_level=account.options_trading_level,
            balance_asof=(
                date.fromisoformat(account.balance_asof)
                if account.balance_asof is not None
                else None
            ),
            intraday_adjustments=Decimal(str(account.intraday_adjustments)),
            pending_reg_taf_fees=Decimal(str(account.pending_reg_taf_fees)),
        )
