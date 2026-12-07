
import sqlite3
from collections.abc import Generator
from typing import Any

import pandas as pd
import pytest

from insider_trading.repository.alpaca.alpaca_repo import AlpacaRepo
from insider_trading.repository.db_connection import DbConnection


class TestAlpacaRepo:
    # Declare class attributes for mypy
    test_table: str
    db_connection: DbConnection
    connection: sqlite3.Connection
    alpaca_repo: AlpacaRepo
    cursor: sqlite3.Cursor

    @pytest.fixture(autouse=True, scope="class")
    @classmethod
    def setup_and_teardown(cls) -> Generator[None, Any]:
        # Setup
        cls.test_table = "test_table"

        cls.db_connection = DbConnection()
        cls.connection = cls.db_connection.connect()

        cls.alpaca_repo = AlpacaRepo(cls.connection)
        cls.cursor = cls.connection.cursor()

        sql = """
            CREATE TABLE IF NOT EXISTS test_table (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alpaca_order_id TEXT,
                client_order_id TEXT,
                created_at TEXT,
                updated_at TEXT,
                submitted_at TEXT,
                filled_at TEXT,
                expired_at TEXT,
                expires_at TEXT,
                canceled_at TEXT,
                failed_at TEXT,
                replaced_at TEXT,
                replaced_by TEXT,
                replaces TEXT,
                order_asset_id TEXT,
                order_symbol TEXT,
                order_asset_class TEXT,
                notional TEXT,
                order_qty TEXT,
                filled_qty TEXT,
                filled_avg_price TEXT,
                order_class TEXT,
                order_type TEXT,
                type TEXT,
                order_side TEXT,
                time_in_force TEXT,
                limit_price TEXT,
                stop_price TEXT,
                order_status TEXT,
                extended_hours INTEGER,
                legs TEXT,
                trail_percent TEXT,
                trail_price TEXT,
                hwm TEXT,
                position_intent TEXT,
                ratio_qty TEXT,
                group_id TEXT,
                group_role TEXT
            )
        """
        cls.cursor.execute(sql)
        cls.connection.commit()

        yield

        # Teardown
        try:
            cls.cursor.execute(f"DROP TABLE IF EXISTS {cls.test_table}")
            cls.connection.commit()
        finally:
            cls.cursor.close()
            cls.connection.close()

    def setup_method(self) -> None:
        # Reset test data before each test
        self.cursor.execute(f"DELETE FROM {self.test_table}")

        insert_statement = f"""
            INSERT INTO {self.test_table} (
                alpaca_order_id,
                client_order_id,
                created_at,
                updated_at,
                submitted_at,
                order_symbol,
                order_qty,
                order_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """

        data = [
            (
                "alpaca-001",
                "order-001",
                "2026-12-01 10:00:00",
                "2026-12-01 10:05:00",
                "2026-12-01 10:00:01",
                "AAPL",
                "10",
                "new",
            ),
            (
                "alpaca-002",
                "order-002",
                "2026-12-02 10:00:00",
                "2026-12-02 10:05:00",
                "2026-12-02 10:00:01",
                "MSFT",
                "5",
                "filled",
            ),
            (
                "alpaca-003",
                "order-003",
                "2026-12-03 10:00:00",
                "2026-12-03 10:05:00",
                "2026-12-03 10:00:01",
                "TSLA",
                "2",
                "canceled",
            ),
        ]

        self.cursor.executemany(insert_statement, data)
        self.connection.commit()

    def test_select_by_client_order_id(self) -> None:
        result = self.alpaca_repo.select_by_client_order_id(
            table_name=self.test_table,
            client_order_id="order-001",
        )
    
        assert len(result) == 1
    
        row = result[0]
    
        # Verify all 37 order columns are returned.
        assert len(row) == 37
    
        # Verify the selected order fields.
        assert row[0] == "alpaca-001"  # alpaca_order_id
        assert row[1] == "order-001"  # client_order_id
        assert row[2] == "2026-12-01 10:00:00"  # created_at
        assert row[3] == "2026-12-01 10:05:00"  # updated_at
        assert row[4] == "2026-12-01 10:00:01"  # submitted_at
        assert row[14] == "AAPL"  # order_symbol
        assert row[17] == "10"  # order_qty
        assert row[27] == "new"  # order_status

    def test_select_by_client_order_id_no_match(self) -> None:
        result = self.alpaca_repo.select_by_client_order_id(
            table_name=self.test_table,
            client_order_id="order-999",
        )

        assert result == []

    def test_insert_from_alpaca_dict(self) -> None:
        data = {
            "alpaca_order_id": "alpaca-004",
            "client_order_id": "order-004",
            "created_at": "2026-12-04 10:00:00",
            "order_symbol": "NVDA",
            "order_qty": "3",
            "order_status": "new",
        }

        self.alpaca_repo.insert_from_alpaca(
            table_name=self.test_table,
            data=data,
        )

        self.cursor.execute(
            f"""
                SELECT client_order_id, order_symbol, order_qty, order_status
                FROM {self.test_table}
                WHERE client_order_id = ?
            """,
            ("order-004",),
        )

        row = self.cursor.fetchone()

        assert row == ("order-004", "NVDA", "3", "new")

    def test_insert_from_alpaca_list(self) -> None:
        data = [
            {
                "alpaca_order_id": "alpaca-004",
                "client_order_id": "order-004",
                "order_symbol": "NVDA",
                "order_qty": "3",
                "order_status": "new",
            },
            {
                "alpaca_order_id": "alpaca-005",
                "client_order_id": "order-005",
                "order_symbol": "AMD",
                "order_qty": "4",
                "order_status": "filled",
            },
        ]

        self.alpaca_repo.insert_from_alpaca(
            table_name=self.test_table,
            data=data,
        )

        self.cursor.execute(
            f"""
                SELECT client_order_id, order_symbol, order_qty, order_status
                FROM {self.test_table}
                WHERE client_order_id IN (?, ?)
                ORDER BY client_order_id
            """,
            ("order-004", "order-005"),
        )

        rows = self.cursor.fetchall()

        assert rows == [
            ("order-004", "NVDA", "3", "new"),
            ("order-005", "AMD", "4", "filled"),
        ]

    def test_insert_from_alpaca_dataframe(self) -> None:
        data = pd.DataFrame(
            [
                {
                    "alpaca_order_id": "alpaca-004",
                    "client_order_id": "order-004",
                    "order_symbol": "NVDA",
                    "order_qty": "3",
                    "order_status": "new",
                }
            ]
        )

        self.alpaca_repo.insert_from_alpaca(
            table_name=self.test_table,
            data=data,
        )

        self.cursor.execute(
            f"""
                SELECT client_order_id, order_symbol, order_qty, order_status
                FROM {self.test_table}
                WHERE client_order_id = ?
            """,
            ("order-004",),
        )

        row = self.cursor.fetchone()

        assert row == ("order-004", "NVDA", "3", "new")

    def test_insert_from_alpaca_empty_list(self) -> None:
        result = self.alpaca_repo.insert_from_alpaca(
            table_name=self.test_table,
            data=[],
        )

        assert result == 0

        self.cursor.execute(f"SELECT COUNT(*) FROM {self.test_table}")
        row = self.cursor.fetchone()

        assert row == (3,)

    def test_insert_from_alpaca_empty_dataframe(self) -> None:
        data = pd.DataFrame()

        result = self.alpaca_repo.insert_from_alpaca(
            table_name=self.test_table,
            data=data,
        )

        assert result == 0

        self.cursor.execute(f"SELECT COUNT(*) FROM {self.test_table}")
        row = self.cursor.fetchone()

        assert row == (3,)

    def test_insert_from_alpaca_invalid_data(self) -> None:
        with pytest.raises(
            ValueError,
            match=(
                "Data must be a pandas DataFrame, a dictionary, "
                "or a list of dictionaries."
            ),
        ):
            self.alpaca_repo.insert_from_alpaca(
                table_name=self.test_table,
                data="invalid data",
            )

    def test_update_from_alpaca_list(self) -> None:
        data = [
            {
                "order_symbol": "AAPL",
                "order_qty": "15",
                "order_status": "filled",
            }
        ]

        updated_rows = self.alpaca_repo.update_from_alpaca(
            table_name=self.test_table,
            data=data,
            where_columns=["client_order_id"],
            where_values=["order-001"],
        )

        assert updated_rows == 1

        self.cursor.execute(
            f"""
                SELECT order_symbol, order_qty, order_status
                FROM {self.test_table}
                WHERE client_order_id = ?
            """,
            ("order-001",),
        )

        row = self.cursor.fetchone()

        assert row == ("AAPL", "15", "filled")

    def test_update_from_alpaca_dataframe(self) -> None:
        data = pd.DataFrame(
            [
                {
                    "order_symbol": "MSFT",
                    "order_qty": "10",
                    "order_status": "filled",
                }
            ]
        )

        updated_rows = self.alpaca_repo.update_from_alpaca(
            table_name=self.test_table,
            data=data,
            where_columns=["client_order_id"],
            where_values=["order-002"],
        )

        assert updated_rows == 1

        self.cursor.execute(
            f"""
                SELECT order_symbol, order_qty, order_status
                FROM {self.test_table}
                WHERE client_order_id = ?
            """,
            ("order-002",),
        )

        row = self.cursor.fetchone()

        assert row == ("MSFT", "10", "filled")

    def test_update_from_alpaca_empty_list(self) -> None:
        result = self.alpaca_repo.update_from_alpaca(
            table_name=self.test_table,
            data=[],
            where_columns=["client_order_id"],
            where_values=["order-001"],
        )

        assert result == 0

        self.cursor.execute(
            f"SELECT order_qty FROM {self.test_table} WHERE client_order_id = ?",
            ("order-001",),
        )

        row = self.cursor.fetchone()

        assert row == ("10",)

    def test_update_from_alpaca_empty_dataframe(self) -> None:
        data = pd.DataFrame()

        result = self.alpaca_repo.update_from_alpaca(
            table_name=self.test_table,
            data=data,
            where_columns=["client_order_id"],
            where_values=["order-001"],
        )

        assert result == 0

    def test_update_from_alpaca_multiple_records(self) -> None:
        data = [
            {
                "order_status": "filled",
            },
            {
                "order_status": "canceled",
            },
        ]

        with pytest.raises(
            ValueError,
            match="Only one record can be updated at a time.",
        ):
            self.alpaca_repo.update_from_alpaca(
                table_name=self.test_table,
                data=data,
                where_columns=["client_order_id"],
                where_values=["order-001"],
            )

    def test_update_from_alpaca_invalid_data(self) -> None:
        with pytest.raises(
            ValueError,
            match="Data must be a pandas DataFrame or a list of dictionaries.",
        ):
            self.alpaca_repo.update_from_alpaca(
                table_name=self.test_table,
                data="invalid data",
                where_columns=["client_order_id"],
                where_values=["order-001"],
            )

    def test_update_from_alpaca_no_matching_rows(self) -> None:
        data = [
            {
                "order_status": "filled",
            }
        ]

        updated_rows = self.alpaca_repo.update_from_alpaca(
            table_name=self.test_table,
            data=data,
            where_columns=["client_order_id"],
            where_values=["order-999"],
        )

        assert updated_rows == 0

    def test_delete_all(self) -> None:
        deleted_rows = self.alpaca_repo.delete_all(
            table_name=self.test_table,
        )

        assert deleted_rows == 3

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == []

    def test_delete_all_empty_table(self) -> None:
        self.alpaca_repo.delete_all(self.test_table)

        deleted_rows = self.alpaca_repo.delete_all(
            table_name=self.test_table,
        )

        assert deleted_rows == 0
