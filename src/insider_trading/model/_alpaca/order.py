from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from alpaca.trading.models import Order as AlpacaOrderModel


@dataclass(frozen=True)
class Order:
    id: UUID
    client_order_id: str
    created_at: datetime
    updated_at: datetime
    submitted_at: datetime | None
    filled_at: datetime | None
    expired_at: datetime | None
    expires_at: datetime | None
    canceled_at: datetime | None
    failed_at: datetime | None
    replaced_at: datetime | None
    replaced_by: UUID | None
    replaces: UUID | None
    asset_id: UUID | None
    symbol: str | None
    asset_class: str | None
    notional: Decimal | None
    qty: Decimal | None
    filled_qty: Decimal | None
    filled_avg_price: Decimal | None
    order_class: str | None
    order_type: str
    type: str
    side: str
    time_in_force: str
    limit_price: Decimal | None
    stop_price: Decimal | None
    status: str
    extended_hours: bool
    legs: list["Order"] | None
    trail_percent: Decimal | None
    trail_price: Decimal | None
    hwm: Decimal | None
    position_intent: str | None
    ratio_qty: Decimal | None
    group_id: UUID | None
    group_role: str | None

    @staticmethod
    def _to_decimal(value: str | float | int | Decimal | None) -> Decimal | None:
        return Decimal(str(value)) if value is not None else None

    @staticmethod
    def _to_string(value: object | None) -> str | None:
        if value is None:
            return None

        return str(getattr(value, "value", value))

    @classmethod
    def from_alpaca(cls, order: AlpacaOrderModel) -> "Order":
        return cls(
            id=order.id,
            client_order_id=order.client_order_id,
            created_at=order.created_at,
            updated_at=order.updated_at,
            submitted_at=order.submitted_at,
            filled_at=order.filled_at,
            expired_at=order.expired_at,
            expires_at=order.expires_at,
            canceled_at=order.canceled_at,
            failed_at=order.failed_at,
            replaced_at=order.replaced_at,
            replaced_by=order.replaced_by,
            replaces=order.replaces,
            asset_id=order.asset_id,
            symbol=order.symbol,
            asset_class=cls._to_string(order.asset_class),
            notional=cls._to_decimal(order.notional),
            qty=cls._to_decimal(order.qty),
            filled_qty=cls._to_decimal(order.filled_qty),
            filled_avg_price=cls._to_decimal(order.filled_avg_price),
            order_class=cls._to_string(order.order_class),
            order_type=cls._to_string(order.type) or "",
            type=cls._to_string(order.type) or "",
            side=cls._to_string(order.side) or "",
            time_in_force=cls._to_string(order.time_in_force) or "",
            limit_price=cls._to_decimal(order.limit_price),
            stop_price=cls._to_decimal(order.stop_price),
            status=cls._to_string(order.status) or "",
            extended_hours=order.extended_hours,
            legs=([cls.from_alpaca(leg) for leg in order.legs] if order.legs is not None else None),
            trail_percent=cls._to_decimal(order.trail_percent),
            trail_price=cls._to_decimal(order.trail_price),
            hwm=cls._to_decimal(order.hwm),
            position_intent=cls._to_string(order.position_intent),
            ratio_qty=cls._to_decimal(order.ratio_qty),
            group_id=order.group_id,
            group_role=cls._to_string(order.group_role),
        )
