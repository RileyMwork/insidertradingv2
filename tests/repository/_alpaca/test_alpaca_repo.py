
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
                client_order_id TEXT,
                order_symbol TEXT,
                order_qty TEXT,
                order_status TEXT,
                cash TEXT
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
            INSERT INTO {self.test_table}
                (client_order_id, order_symbol, order_qty, order_status, cash)
            VALUES (?, ?, ?, ?, ?)
        """

        data = [
            ("order-001", "AAPL", "10", "new", "3000"),
            ("order-002", "MSFT", "5", "filled", "2500"),
            ("order-003", "TSLA", "2", "canceled", "2000"),
        ]

        self.cursor.executemany(insert_statement, data)
        self.connection.commit()

    def test_select_by_client_order_id(self) -> None:
        result = self.alpaca_repo.select_by_client_order_id(
            table_name=self.test_table,
            client_order_id="order-001",
        )
    
        assert len(result) == 1
        assert result[0] == (
            1,
            "order-001",
            "AAPL",
            "10",
            "new",
            "3000",
        )
    
    
    def test_select_by_client_order_id_no_match(self) -> None:
        result = self.alpaca_repo.select_by_client_order_id(
            table_name=self.test_table,
            client_order_id="order-999",
        )
    
        assert result == []

    def test_insert_from_alpaca_list(self) -> None:
        data = [
            {
                "client_order_id": "order-004",
                "order_symbol": "NVDA",
                "order_qty": "3",
                "order_status": "new",
                "cash": "1500",
            },
            {
                "client_order_id": "order-005",
                "order_symbol": "AMD",
                "order_qty": "4",
                "order_status": "filled",
                "cash": "1200",
            },
        ]

        self.alpaca_repo.insert_from_alpaca(
            table_name=self.test_table,
            data=data,
        )

        self.cursor.execute(
            f"""
                SELECT client_order_id, order_symbol, order_qty, order_status, cash
                FROM {self.test_table}
                WHERE client_order_id IN (?, ?)
                ORDER BY client_order_id
            """,
            ("order-004", "order-005"),
        )

        rows = self.cursor.fetchall()

        assert rows == [
            ("order-004", "NVDA", "3", "new", "1500"),
            ("order-005", "AMD", "4", "filled", "1200"),
        ]

    def test_insert_from_alpaca_dataframe(self) -> None:
        data = pd.DataFrame(
            [
                {
                    "client_order_id": "order-004",
                    "order_symbol": "NVDA",
                    "order_qty": "3",
                    "order_status": "new",
                    "cash": "1500",
                }
            ]
        )

        self.alpaca_repo.insert_from_alpaca(
            table_name=self.test_table,
            data=data,
        )

        self.cursor.execute(
            f"""
                SELECT client_order_id, order_symbol, order_qty, order_status, cash
                FROM {self.test_table}
                WHERE client_order_id = ?
            """,
            ("order-004",),
        )

        row = self.cursor.fetchone()

        assert row == ("order-004", "NVDA", "3", "new", "1500")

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
            match="Data must be a pandas DataFrame or a list of dictionaries.",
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
