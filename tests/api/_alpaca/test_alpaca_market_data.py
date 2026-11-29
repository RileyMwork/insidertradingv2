import os
from datetime import datetime
from decimal import Decimal

import pytest
from dotenv import load_dotenv

from insider_trading.api._alpaca.alpaca_market_data import AlpacaMarketData
from insider_trading.model._alpaca.quote import Quote

load_dotenv()


class TestAlpacaMarketData:
    alpaca: AlpacaMarketData
    symbol: str = "AAPL"

    @pytest.fixture(autouse=True)
    def setup_and_teardown(self) -> None:
        api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
        api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

        if not api_key or not api_secret:
            pytest.skip("Alpaca paper API credentials are not configured.")

        self.alpaca = AlpacaMarketData(
            api_key=api_key,
            api_secret=api_secret,
        )

    def test_get_latest_stock_quote(self) -> None:
        quote = self.alpaca.get_latest_stock_quote(self.symbol)

        assert isinstance(quote, Quote)
        assert quote.symbol == self.symbol
        assert isinstance(quote.timestamp, datetime)
        assert isinstance(quote.bid_price, Decimal)
        assert isinstance(quote.bid_size, Decimal)
        assert isinstance(quote.bid_exchange, str)
        assert isinstance(quote.ask_price, Decimal)
        assert isinstance(quote.ask_size, Decimal)
        assert isinstance(quote.ask_exchange, str)
        assert isinstance(quote.conditions, list)
        assert isinstance(quote.tape, str)

    def test_get_timestamp(self) -> None:
        timestamp = self.alpaca.get_timestamp(self.symbol)

        assert isinstance(timestamp, datetime)

    def test_get_bid_price(self) -> None:
        bid_price = self.alpaca.get_bid_price(self.symbol)

        assert isinstance(bid_price, Decimal)

    def test_get_bid_size(self) -> None:
        bid_size = self.alpaca.get_bid_size(self.symbol)

        assert isinstance(bid_size, Decimal)

    def test_get_ask_price(self) -> None:
        ask_price = self.alpaca.get_ask_price(self.symbol)

        assert isinstance(ask_price, Decimal)

    def test_get_ask_size(self) -> None:
        ask_size = self.alpaca.get_ask_size(self.symbol)

        assert isinstance(ask_size, Decimal)
