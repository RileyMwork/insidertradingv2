
import os
import uuid
from decimal import Decimal

import pytest
from alpaca.trading.enums import OrderSide, TimeInForce
from dotenv import load_dotenv

from insider_trading.api._alpaca.alpaca_order import AlpacaOrder
from insider_trading.model._alpaca.order import Order

load_dotenv()


class TestAlpacaOrder:
    alpaca: AlpacaOrder
    qty: str = "1"
    ticker: str = "CURI"
    buy_limit_price: str = "100.00"

    @pytest.fixture(autouse=True)
    def setup(self) -> None:
        api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
        api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

        if not api_key or not api_secret:
            pytest.skip("Alpaca paper API credentials are not configured.")

        self.alpaca = AlpacaOrder(
            api_key=api_key,
            api_secret=api_secret,
            paper=True,
        )

    def test_limit_buy_order(self) -> None:
        client_order_id = f"test-buy-{uuid.uuid4()}"

        order = self.alpaca.limit_order(
            ticker=self.ticker,
            qty=self.qty,
            side=OrderSide.BUY,
            time_in_force=TimeInForce.DAY,
            limit_price=self.buy_limit_price,
            client_order_id=client_order_id,
        )

        assert isinstance(order, Order)
        assert order.symbol == self.ticker
        assert order.qty == Decimal(self.qty)
        assert order.side == "buy"
        assert order.limit_price == Decimal(self.buy_limit_price)
        assert order.client_order_id == client_order_id
        assert order.status in {"accepted", "new", "pending_new"}

        # Verify order can be retrieved by symbol.
        symbol_orders = self.alpaca.get_orders(symbol=self.ticker)

        assert any(
            existing_order.client_order_id == client_order_id
            for existing_order in symbol_orders
        )

        # Verify order can be retrieved by client order ID.
        filtered_orders = self.alpaca.get_orders(
            client_order_id=client_order_id,
        )

        assert len(filtered_orders) == 1
        assert filtered_orders[0].id == order.id

        # Verify order getters.
        assert self.alpaca.get_client_order_id(order) == order.client_order_id

        # Verify timestamps.
        created_at = self.alpaca.get_created_at(client_order_id)
        updated_at = self.alpaca.get_updated_at(client_order_id)
        submitted_at = self.alpaca.get_submitted_at(client_order_id)

        assert created_at == order.created_at
        assert updated_at is not None
        assert updated_at >= created_at
        assert submitted_at is not None
        assert submitted_at >= created_at

        # Optional lifecycle timestamps.
        assert self.alpaca.get_filled_at(client_order_id) == order.filled_at
        assert self.alpaca.get_expired_at(client_order_id) == order.expired_at
        assert self.alpaca.get_expires_at(client_order_id) == order.expires_at
        assert self.alpaca.get_canceled_at(client_order_id) == order.canceled_at
        assert self.alpaca.get_failed_at(client_order_id) == order.failed_at

        # Verify asset and symbol.
        assert self.alpaca.get_asset_id(client_order_id) == order.asset_id
        assert self.alpaca.get_symbol(client_order_id) == order.symbol

        # Verify quantities and notional.
        assert self.alpaca.get_notional(client_order_id) == order.notional
        assert self.alpaca.get_qty(client_order_id) == order.qty
        assert self.alpaca.get_filled_qty(client_order_id) == order.filled_qty
        assert self.alpaca.get_filled_avg_price(client_order_id) == order.filled_avg_price

        # Verify order configuration.
        assert self.alpaca.get_order_class(client_order_id) == order.order_class
        assert self.alpaca.get_order_type(client_order_id) == order.type
        assert self.alpaca.get_side(client_order_id) == order.side
        assert self.alpaca.get_time_in_force(client_order_id) == order.time_in_force

        # Verify prices and status.
        assert self.alpaca.get_limit_price(client_order_id) == order.limit_price
        assert self.alpaca.get_stop_price(client_order_id) == order.stop_price
        status = self.alpaca.get_status(client_order_id)

        assert status in {"accepted", "pending_new", "new"}
