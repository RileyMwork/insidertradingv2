
import logging
import os
import sqlite3
from collections.abc import Generator
from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pandas as pd
import pytest
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, TimeInForce
from dotenv import load_dotenv

from insider_trading.model._alpaca.account import Account
from insider_trading.model._alpaca.order import Order
from insider_trading.model._alpaca.position import Position
from insider_trading.model._alpaca.quote import Quote
from insider_trading.service.alpaca_service import AlpacaService


class TestAlpacaService:
    # Declare class attributes for mypy
    service: AlpacaService
    connection: sqlite3.Connection
    cursor: sqlite3.Cursor
    trading_client: TradingClient
    account: Account
    order: Order
    logger: logging.Logger

    ticker = "AAPL"
    qty = "1"
    limit_price = "1.00"

    @pytest.fixture(autouse=True, scope="class")
    @classmethod
    def setup_and_teardown(cls) -> Generator[None, Any]:
        # Setup
        load_dotenv()

        api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
        secret_key = os.getenv("TEST_ACCOUNT_1_API_SECRET")

        if not api_key or not secret_key:
            pytest.skip("Alpaca paper trading credentials are not configured.")

        cls.service = AlpacaService(api_key, secret_key)
        cls.connection = cls.service.connection
        cls.cursor = cls.connection.cursor()
        cls.trading_client = TradingClient(
            api_key,
            secret_key,
            paper=True,
        )
        cls.logger = logging.getLogger(__name__)

        cls.create_test_tables()

        cls.account = cls.service.get_account_info()

        # Submit a real paper limit order.
        # The low limit price is intended to avoid execution.
        cls.order = cls.service.alpaca_order.limit_order(
            ticker=cls.ticker,
            qty=cls.qty,
            side=OrderSide.BUY,
            time_in_force=TimeInForce.DAY,
            limit_price=cls.limit_price,
            client_order_id=f"test-{uuid4()}",
        )

        yield

        # Teardown
        try:
            # Cancel the test order if it has not already completed.
            try:
                cls.trading_client.cancel_order_by_id(cls.order.id)
                cls.logger.info(
                    "Canceled test paper order %s.",
                    cls.order.id,
                )
            except Exception:
                cls.logger.exception(
                    "Unable to cancel test paper order %s. "
                    "It may already be completed or canceled.",
                    cls.order.id,
                )

        finally:
            cls.cursor.close()
            cls.service.close()

    @classmethod
    def create_test_tables(cls) -> None:
        """Create the SQLite tables used by AlpacaService tests."""
        table_definitions = {
            cls.service.alpaca_repo.account_history: (
                cls.service.ACCOUNT_DB_COLUMNS,
                ["recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"],
            ),
            cls.service.alpaca_repo.pending_order: (
                cls.service.ORDER_DB_COLUMNS,
                [],
            ),
            cls.service.alpaca_repo.active_position: (
                cls.service.ORDER_DB_COLUMNS
                + cls.service.POSITION_DB_COLUMNS,
                [],
            ),
            cls.service.alpaca_repo.position_history: (
                cls.service.ORDER_DB_COLUMNS
                + cls.service.POSITION_DB_COLUMNS,
                [],
            ),
        }

        for table_name, (columns, extra_columns) in table_definitions.items():
            definitions = [
                "id INTEGER PRIMARY KEY AUTOINCREMENT",
                *extra_columns,
                *(f"{column} TEXT" for column in columns),
            ]

            sql = (
                f"CREATE TABLE IF NOT EXISTS {table_name} "
                f"({', '.join(definitions)})"
            )

            cls.cursor.execute(sql)

        cls.connection.commit()

    # ------------------------------------------------------------------
    # Account
    # ------------------------------------------------------------------

    def test_get_account_info_returns_account(self) -> None:
        account = self.service.get_account_info()

        assert isinstance(account, Account)
        assert account.id == self.account.id

    def test_get_account_info_hits_live_paper_endpoint(self) -> None:
        account = self.service.get_account_info()

        assert account.id is not None
        assert account.account_number is not None
        assert account.status is not None
        assert account.currency is not None

    def test_insert_account_info(self) -> None:
        self.service.insert_account_info()

        row = self.cursor.execute(
            """
            SELECT alpaca_account_id
            FROM account_history
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

        assert row is not None
        assert row[0] == str(self.account.id)

    def test_insert_account_info_logs_success(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        with caplog.at_level(logging.INFO):
            self.service.insert_account_info()

        assert "Inserted account history." in caplog.text

    def test_get_sorted_account_history_returns_dataframe(self) -> None:
        self.service.insert_account_info()

        result = self.service.get_sorted_account_history()

        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert "recorded_at" in result.columns
        assert pd.api.types.is_datetime64_any_dtype(
            result["recorded_at"]
        )

    def test_get_sorted_account_history_with_limit(self) -> None:
        self.service.insert_account_info()
        self.service.insert_account_info()

        result = self.service.get_sorted_account_history(limit=1)

        assert len(result) == 1

    def test_get_sorted_account_history_rejects_zero_limit(self) -> None:
        with pytest.raises(
            ValueError,
            match="Limit must be greater than zero",
        ):
            self.service.get_sorted_account_history(limit=0)

    def test_get_sorted_account_history_rejects_negative_limit(self) -> None:
        with pytest.raises(
            ValueError,
            match="Limit must be greater than zero",
        ):
            self.service.get_sorted_account_history(limit=-1)

    # ------------------------------------------------------------------
    # Assets
    # ------------------------------------------------------------------

    def test_get_asset_hits_live_paper_endpoint(self) -> None:
        asset = self.service.alpaca_asset.get_asset(self.ticker)
    
        assert asset.symbol == self.ticker
        assert asset.exchange is not None
        assert asset.status is not None

    # ------------------------------------------------------------------
    # Market data
    # ------------------------------------------------------------------

    def test_get_latest_stock_quote_hits_live_endpoint(self) -> None:
        quote = self.service.get_latest_stock_quote(self.ticker)

        assert isinstance(quote, Quote)
        assert quote.timestamp is not None
        assert quote.bid_price is not None
        assert quote.ask_price is not None

    # ------------------------------------------------------------------
    # Positions
    # ------------------------------------------------------------------

    def test_get_all_positions_hits_live_paper_endpoint(self) -> None:
        positions = self.service.get_all_positions()

        assert isinstance(positions, list)

        for position in positions:
            assert isinstance(position, Position)
            assert position.symbol
            assert position.asset_id is not None

    def test_get_position_hits_live_paper_endpoint(self) -> None:
        positions = self.service.get_all_positions()

        if not positions:
            pytest.skip("No open positions in the Alpaca paper account.")

        expected_position = positions[0]
        actual_position = self.service.get_position(
            expected_position.symbol
        )

        assert isinstance(actual_position, Position)
        assert actual_position.symbol == expected_position.symbol
        assert actual_position.asset_id == expected_position.asset_id

    def test_position_to_db(self) -> None:
        positions = self.service.get_all_positions()

        if not positions:
            pytest.skip("No open positions in the Alpaca paper account.")

        position = positions[0]
        result = self.service._position_to_db(position)

        assert result["position_symbol"] == position.symbol
        assert result["position_asset_id"] == str(position.asset_id)
        assert result["position_qty"] == str(position.qty)
        assert result["avg_entry_price"] == str(position.avg_entry_price)

    def test_insert_position_into_position_history(self) -> None:
        positions = self.service.get_all_positions()

        if not positions:
            pytest.skip("No open positions in the Alpaca paper account.")

        position = positions[0]

        self.service.insert_position_into_position_history(
            position,
            self.order,
        )

        row = self.cursor.execute(
            """
            SELECT position_symbol, alpaca_order_id
            FROM position_history
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

        assert row is not None
        assert row[0] == position.symbol
        assert row[1] == str(self.order.id)

    def test_insert_position_into_active_positions(self) -> None:
        positions = self.service.get_all_positions()

        if not positions:
            pytest.skip("No open positions in the Alpaca paper account.")

        position = positions[0]

        self.service.insert_position_into_active_positions(
            position,
            self.order,
        )

        row = self.cursor.execute(
            """
            SELECT position_symbol, alpaca_order_id
            FROM active_position
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

        assert row is not None
        assert row[0] == position.symbol
        assert row[1] == str(self.order.id)

    def test_insert_position_rejects_invalid_table(self) -> None:
        positions = self.service.get_all_positions()

        if not positions:
            pytest.skip("No open positions in the Alpaca paper account.")

        with pytest.raises(
            ValueError,
            match="Unsupported position table",
        ):
            self.service.insert_position(
                positions[0],
                self.order,
                "invalid_table",
            )

    def test_delete_all_from_active_positions(self) -> None:
        self.service.delete_all_from_active_positions()

        row = self.cursor.execute(
            "SELECT COUNT(*) FROM active_position"
        ).fetchone()

        assert row is not None
        assert row[0] == 0

    # ------------------------------------------------------------------
    # Orders
    # ------------------------------------------------------------------

    def test_live_paper_order_submission(self) -> None:
        assert isinstance(self.order, Order)
        assert self.order.id is not None
        assert self.order.client_order_id.startswith("test-")
        assert self.order.symbol == self.ticker
        assert self.order.qty == Decimal(self.qty)
        assert self.order.side == "buy"
        assert self.order.limit_price == Decimal(self.limit_price)

    def test_order_to_db(self) -> None:
        result = self.service._order_to_db(self.order)

        assert result["alpaca_order_id"] == str(self.order.id)
        assert result["client_order_id"] == self.order.client_order_id
        assert result["order_symbol"] == self.ticker
        assert result["order_qty"] == self.qty
        assert result["order_side"] == "buy"

    def test_insert_order_into_pending_orders(self) -> None:
        self.service.insert_order_into_pending_orders(self.order)

        row = self.cursor.execute(
            """
            SELECT alpaca_order_id, client_order_id, order_symbol
            FROM pending_order
            WHERE client_order_id = ?
            """,
            (self.order.client_order_id,),
        ).fetchone()

        assert row is not None
        assert row[0] == str(self.order.id)
        assert row[1] == self.order.client_order_id
        assert row[2] == self.ticker

    def test_get_order_returns_inserted_order(self) -> None:
        self.service.insert_order_into_pending_orders(self.order)

        result = self.service.get_order(self.order.client_order_id)

        assert result is not None
        assert result.id == self.order.id
        assert result.client_order_id == self.order.client_order_id
        assert result.symbol == self.order.symbol
        assert result.qty == self.order.qty
        assert result.side == self.order.side

    def test_get_order_returns_none_when_not_found(self) -> None:
        result = self.service.get_order(
            f"missing-{uuid4()}"
        )

        assert result is None

    def test_get_order_logs_when_not_found(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        client_order_id = f"missing-{uuid4()}"

        with caplog.at_level(logging.INFO):
            result = self.service.get_order(client_order_id)

        assert result is None
        assert "No pending order found" in caplog.text

    def test_order_from_db_rejects_invalid_row_length(self) -> None:
        with pytest.raises(
            ValueError,
            match="Pending order row does not match",
        ):
            self.service._order_from_db(())

    def test_delete_all_from_pending_orders(self) -> None:
        self.service.insert_order_into_pending_orders(self.order)

        self.service.delete_all_from_pending_orders()

        row = self.cursor.execute(
            "SELECT COUNT(*) FROM pending_order"
        ).fetchone()

        assert row is not None
        assert row[0] == 0

    # ------------------------------------------------------------------
    # Conversion helpers
    # ------------------------------------------------------------------

    def test_sqlite_value_converts_decimal(self) -> None:
        result = self.service._sqlite_value(Decimal("12.50"))

        assert result == "12.50"

    def test_sqlite_value_converts_uuid(self) -> None:
        value = uuid4()

        result = self.service._sqlite_value(value)

        assert result == str(value)

    def test_sqlite_value_converts_datetime(self) -> None:
        value = datetime(2026, 12, 1, 10, 30)

        result = self.service._sqlite_value(value)

        assert result == "2026-12-01T10:30:00"

    def test_sqlite_value_converts_boolean(self) -> None:
        assert self.service._sqlite_value(True) == 1
        assert self.service._sqlite_value(False) == 0

    def test_datetime_from_db(self) -> None:
        result = self.service._datetime_from_db(
            "2026-12-01T10:30:00"
        )

        assert result == datetime(2026, 12, 1, 10, 30)

    def test_datetime_from_db_returns_none(self) -> None:
        assert self.service._datetime_from_db(None) is None

    def test_decimal_from_db(self) -> None:
        result = self.service._decimal_from_db("12.50")

        assert result == Decimal("12.50")

    def test_decimal_from_db_returns_none(self) -> None:
        assert self.service._decimal_from_db(None) is None

    def test_uuid_from_db(self) -> None:
        expected_uuid = uuid4()

        result = self.service._uuid_from_db(str(expected_uuid))

        assert result == expected_uuid

    def test_uuid_from_db_returns_none(self) -> None:
        assert self.service._uuid_from_db(None) is None
