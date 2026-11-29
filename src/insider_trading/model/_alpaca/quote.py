from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from alpaca.data.models import Quote as AlpacaQuoteModel


@dataclass(frozen=True)
class Quote:
    symbol: str
    timestamp: datetime
    bid_price: Decimal
    bid_size: Decimal
    bid_exchange: str | None
    ask_price: Decimal
    ask_size: Decimal
    ask_exchange: str | None
    conditions: list[str] | str | None
    tape: str | None

    @classmethod
    def from_alpaca(cls, quote: AlpacaQuoteModel) -> "Quote":
        return cls(
            symbol=quote.symbol,
            timestamp=quote.timestamp,
            bid_price=Decimal(str(quote.bid_price)),
            bid_size=Decimal(str(quote.bid_size)),
            bid_exchange=quote.bid_exchange,
            ask_price=Decimal(str(quote.ask_price)),
            ask_size=Decimal(str(quote.ask_size)),
            ask_exchange=quote.ask_exchange,
            conditions=quote.conditions,
            tape=quote.tape,
        )
