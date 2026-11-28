from dataclasses import dataclass
from decimal import Decimal

from alpaca.trading.models import Asset as AlpacaAsset


@dataclass(frozen=True)
class Asset:
    asset_class: str
    exchange: str
    symbol: str
    name: str | None
    status: str
    tradable: bool
    marginable: bool
    shortable: bool
    fractionable: bool
    min_order_size: Decimal | None
    min_trade_increment: Decimal | None
    price_increment: Decimal | None
    attributes: tuple[str, ...]
    borrow_status: str | None
    cusip: str | None
    margin_requirement_long: Decimal | None
    margin_requirement_short: Decimal | None

    @classmethod
    def from_alpaca(cls, asset: AlpacaAsset) -> "Asset":
        return cls(
            asset_class=asset.asset_class.value,
            exchange=asset.exchange.value,
            symbol=asset.symbol,
            name=asset.name,
            status=asset.status.value,
            tradable=asset.tradable,
            marginable=asset.marginable,
            shortable=asset.shortable,
            fractionable=asset.fractionable,
            min_order_size=(
                Decimal(str(asset.min_order_size)) if asset.min_order_size is not None else None
            ),
            min_trade_increment=(
                Decimal(str(asset.min_trade_increment))
                if asset.min_trade_increment is not None
                else None
            ),
            price_increment=(
                Decimal(str(asset.price_increment)) if asset.price_increment is not None else None
            ),
            attributes=tuple(asset.attributes or ()),
            borrow_status=(asset.borrow_status.value if asset.borrow_status is not None else None),
            cusip=asset.cusip,
            margin_requirement_long=(
                Decimal(str(asset.margin_requirement_long))
                if asset.margin_requirement_long is not None
                else None
            ),
            margin_requirement_short=(
                Decimal(str(asset.margin_requirement_short))
                if asset.margin_requirement_short is not None
                else None
            ),
        )
