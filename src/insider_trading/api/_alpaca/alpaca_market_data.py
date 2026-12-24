import logging
from datetime import datetime
from decimal import Decimal

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.models import Quote as AlpacaQuoteModel
from alpaca.data.requests import StockLatestQuoteRequest, StockLatestTradeRequest

from insider_trading.model._alpaca.quote import Quote


class AlpacaMarketData:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
    ) -> None:
        self.client = StockHistoricalDataClient(
            api_key=api_key,
            secret_key=api_secret,
        )
        self.logger = logging.getLogger(__name__)

    def get_latest_stock_quote(self, symbol: str) -> Quote:
        self.logger.info("Retrieving latest stock quote for %s", symbol)

        try:
            request = StockLatestQuoteRequest(
                symbol_or_symbols=symbol,
            )

            quotes = self.client.get_stock_latest_quote(request)
            quote = quotes.get(symbol)

            if not isinstance(quote, AlpacaQuoteModel):
                raise TypeError(f"Expected an Alpaca Quote object for {symbol}")

            converted_quote = Quote.from_alpaca(quote)

            self.logger.info(
                "Retrieved quote for %s: bid=%s, ask=%s",
                symbol,
                converted_quote.bid_price,
                converted_quote.ask_price,
            )

            return converted_quote

        except Exception:
            self.logger.exception(
                "Failed to retrieve quote for %s",
                symbol,
            )
            raise
    
    def get_latest_trade_price(self, symbol: str) -> Decimal:
        request = StockLatestTradeRequest(
        symbol_or_symbols=symbol,
        )

        trades = self.client.get_stock_latest_trade(request)
        latest_trade = trades[symbol]

        current_price = Decimal(str(latest_trade.price))  # noqa: F821
        self.logger.info(
                "Latest Trade Price for %s: %f",
                symbol,
                current_price
            )
        return current_price

    def get_timestamp(self, symbol: str) -> datetime:
        return self.get_latest_stock_quote(symbol).timestamp

    def get_bid_price(self, symbol: str) -> Decimal:
        return self.get_latest_stock_quote(symbol).bid_price

    def get_bid_size(self, symbol: str) -> Decimal:
        return self.get_latest_stock_quote(symbol).bid_size

    def get_ask_price(self, symbol: str) -> Decimal:
        return self.get_latest_stock_quote(symbol).ask_price

    def get_ask_size(self, symbol: str) -> Decimal:
        return self.get_latest_stock_quote(symbol).ask_size
