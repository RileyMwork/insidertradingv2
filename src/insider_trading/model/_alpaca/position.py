from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from alpaca.trading.models import Position as AlpacaPosition


@dataclass(frozen=True)
class Position:
    asset_class: str
    asset_id: UUID
    asset_marginable: bool | None
    avg_entry_price: Decimal
    avg_entry_swap_rate: Decimal | None
    change_today: Decimal
    cost_basis: Decimal
    current_price: Decimal
    exchange: str
    lastday_price: Decimal
    market_value: Decimal
    prev_swap_rate: Decimal | None
    qty: Decimal
    qty_available: Decimal
    side: str
    swap_rate: Decimal | None
    symbol: str
    unrealized_intraday_pl: Decimal
    unrealized_intraday_plpc: Decimal
    unrealized_pl: Decimal
    unrealized_plpc: Decimal
    usd: Decimal | None

    @classmethod
    def from_alpaca(cls, position: AlpacaPosition) -> "Position":
        return cls(
            asset_class=str(position.asset_class),
            asset_id=position.asset_id,
            asset_marginable=position.asset_marginable,
            avg_entry_price=Decimal(str(position.avg_entry_price)),
            avg_entry_swap_rate=(
                Decimal(str(position.avg_entry_swap_rate))
                if position.avg_entry_swap_rate is not None
                else None
            ),
            change_today=Decimal(str(position.change_today)),
            cost_basis=Decimal(str(position.cost_basis)),
            current_price=Decimal(str(position.current_price)),
            exchange=str(position.exchange),
            lastday_price=Decimal(str(position.lastday_price)),
            market_value=Decimal(str(position.market_value)),
            prev_swap_rate=(
                Decimal(str(position.prev_swap_rate))
                if position.prev_swap_rate is not None
                else None
            ),
            qty=Decimal(str(position.qty)),
            qty_available=Decimal(str(position.qty_available)),
            side=str(position.side),
            swap_rate=(
                Decimal(str(position.swap_rate)) if position.swap_rate is not None else None
            ),
            symbol=position.symbol,
            unrealized_intraday_pl=Decimal(str(position.unrealized_intraday_pl)),
            unrealized_intraday_plpc=Decimal(str(position.unrealized_intraday_plpc)),
            unrealized_pl=Decimal(str(position.unrealized_pl)),
            unrealized_plpc=Decimal(str(position.unrealized_plpc)),
            usd=(Decimal(str(position.usd)) if position.usd is not None else None),
        )
