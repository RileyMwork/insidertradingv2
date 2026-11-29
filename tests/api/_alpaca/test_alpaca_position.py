import os
from decimal import Decimal

import pytest
from dotenv import load_dotenv

from insider_trading.api._alpaca.alpaca_position import AlpacaPosition
from insider_trading.model._alpaca.position import Position

load_dotenv()


class TestAlpacaPosition:
    alpaca: AlpacaPosition
    symbol: str = "LTCUSD"

    @pytest.fixture(autouse=True)
    def setup(self) -> None:
        api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
        api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

        if not api_key or not api_secret:
            pytest.skip("Alpaca paper API credentials are not configured.")

        self.alpaca = AlpacaPosition(
            api_key=api_key,
            api_secret=api_secret,
            paper=True,
        )

    def test_get_all_positions(self) -> None:
        positions = self.alpaca.get_all_positions()

        assert isinstance(positions, list)
        assert all(isinstance(position, Position) for position in positions)

    def test_get_position(self) -> None:
        position = self.alpaca.get_position(self.symbol)

        assert isinstance(position, Position)
        assert position.symbol == self.symbol
        assert position.asset_id
        assert position.asset_class
        assert position.exchange
        assert position.side

    def test_get_avg_entry_price(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_price = self.alpaca.get_avg_entry_price(self.symbol)

        assert actual_price == position.avg_entry_price
        assert isinstance(actual_price, Decimal)

    def test_get_change_today(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_change = self.alpaca.get_change_today(self.symbol)

        assert actual_change == position.change_today
        assert isinstance(actual_change, Decimal)

    def test_get_cost_basis(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_cost_basis = self.alpaca.get_cost_basis(self.symbol)

        assert actual_cost_basis == position.cost_basis
        assert isinstance(actual_cost_basis, Decimal)

    def test_get_current_price(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_price = self.alpaca.get_current_price(self.symbol)

        assert actual_price == position.current_price
        assert isinstance(actual_price, Decimal)

    def test_get_lastday_price(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_price = self.alpaca.get_lastday_price(self.symbol)

        assert actual_price == position.lastday_price
        assert isinstance(actual_price, Decimal)

    def test_get_market_value(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_market_value = self.alpaca.get_market_value(self.symbol)

        assert actual_market_value == position.market_value
        assert isinstance(actual_market_value, Decimal)

    def test_get_qty(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_qty = self.alpaca.get_qty(self.symbol)

        assert actual_qty == position.qty
        assert isinstance(actual_qty, Decimal)

    def test_get_qty_available(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_qty = self.alpaca.get_qty_available(self.symbol)

        assert actual_qty == position.qty_available
        assert isinstance(actual_qty, Decimal)

    def test_get_side(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_side = self.alpaca.get_side(self.symbol)

        assert actual_side == position.side
        assert isinstance(actual_side, str)

    def test_get_symbol(self) -> None:
        position = self.alpaca.get_position(self.symbol)
        actual_symbol = self.alpaca.get_symbol(self.symbol)

        assert actual_symbol == position.symbol
        assert isinstance(actual_symbol, str)
