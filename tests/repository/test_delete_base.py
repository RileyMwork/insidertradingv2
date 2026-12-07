
import sqlite3
from collections.abc import Generator
from typing import Any

import pytest

from insider_trading.repository.db_connection import DbConnection
from insider_trading.repository.delete_base import DeleteBase


class TestDeleteBase:
    # Declare class attributes for mypy
    test_table: str
    db_connection: DbConnection
    connection: sqlite3.Connection
    delete_base: DeleteBase
    cursor: sqlite3.Cursor

    @pytest.fixture(autouse=True, scope="class")
    @classmethod
    def setup_and_teardown(cls) -> Generator[None, Any]:
        # Setup
        cls.test_table = "test_table"

        cls.db_connection = DbConnection()
        cls.connection = cls.db_connection.connect()

        cls.delete_base = DeleteBase(cls.connection)
        cls.cursor = cls.connection.cursor()

        sql = """
            CREATE TABLE IF NOT EXISTS test_table (
                id INTEGER PRIMARY KEY,
                name TEXT,
                age INTEGER
            )
        """
        cls.cursor.execute(sql)

        yield

        # Teardown
        try:
            cls.cursor.execute("DROP TABLE IF EXISTS test_table")
            cls.connection.commit()
        finally:
            cls.cursor.close()
            cls.connection.close()

    def setup_method(self) -> None:
        """Seed the table before each test."""
        self.delete_base.delete_all(self.test_table)

        insert_statement = f"""
            INSERT INTO {self.test_table} (name, age)
            VALUES (?, ?)
        """
        data = [("Alice", 30), ("Bob", 25), ("Charlie", 35)]
        self.cursor.executemany(insert_statement, data)
        self.connection.commit()

    def test_delete(self) -> None:
        deleted_rows = self.delete_base.delete(
            table_name=self.test_table,
            where_columns=["name"],
            where_values=["Alice"],
        )

        assert deleted_rows == 1

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [(2, "Bob", 25), (3, "Charlie", 35)]

    def test_delete_multiple_conditions(self) -> None:
        deleted_rows = self.delete_base.delete(
            table_name=self.test_table,
            where_columns=["name", "age"],
            where_values=["Alice", 30],
        )

        assert deleted_rows == 1

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [(2, "Bob", 25), (3, "Charlie", 35)]

    def test_delete_without_where_conditions(self) -> None:
        deleted_rows = self.delete_base.delete(
            table_name=self.test_table,
        )

        assert deleted_rows == 3

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == []

    def test_delete_all(self) -> None:
        deleted_rows = self.delete_base.delete_all(self.test_table)

        assert deleted_rows == 3

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == []

    def test_delete_where_columns_values_length_mismatch(self) -> None:
        with pytest.raises(
            ValueError,
            match="where_columns and where_values must have the same length.",
        ):
            self.delete_base.delete(
                table_name=self.test_table,
                where_columns=["name", "age"],
                where_values=["Alice"],
            )

    def test_delete_no_matching_rows(self) -> None:
        deleted_rows = self.delete_base.delete(
            table_name=self.test_table,
            where_columns=["name"],
            where_values=["David"],
        )

        assert deleted_rows == 0

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [
            (1, "Alice", 30),
            (2, "Bob", 25),
            (3, "Charlie", 35),
        ]
