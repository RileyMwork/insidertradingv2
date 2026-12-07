
import sqlite3
from collections.abc import Generator
from typing import Any

import pytest

from insider_trading.repository.db_connection import DbConnection
from insider_trading.repository.update_base import UpdateBase


class TestUpdateBase:
    # Declare class attributes for mypy
    test_table: str
    db_connection: DbConnection
    connection: sqlite3.Connection
    update_base: UpdateBase
    cursor: sqlite3.Cursor

    @pytest.fixture(autouse=True, scope="class")
    @classmethod
    def setup_and_teardown(cls) -> Generator[None, Any]:
        # Setup
        cls.test_table = "test_table"

        cls.db_connection = DbConnection()
        cls.connection = cls.db_connection.connect()

        cls.update_base = UpdateBase(cls.connection)
        cls.cursor = cls.connection.cursor()

        sql = """
            CREATE TABLE IF NOT EXISTS test_table (
                id INTEGER PRIMARY KEY,
                name TEXT,
                age INTEGER
            )
        """
        cls.cursor.execute(sql)

        cls.connection.commit()

        yield

        # Teardown
        try:
            cls.cursor.execute("DROP TABLE IF EXISTS test_table")
            cls.connection.commit()
        finally:
            cls.cursor.close()
            cls.connection.close()

    def setup_method(self) -> None:
        # Reset test data before each test
        self.cursor.execute(f"DELETE FROM {self.test_table}")

        insert_statement = f"""
            INSERT INTO {self.test_table} (name, age)
            VALUES (?, ?)
        """
        data = [("Alice", 30), ("Bob", 25), ("Charlie", 35)]
        self.cursor.executemany(insert_statement, data)

        self.connection.commit()

    def test_update(self) -> None:
        updated_rows = self.update_base.update(
            table_name=self.test_table,
            set_columns=["age"],
            set_values=[31],
            where_columns=["name"],
            where_values=["Alice"],
        )

        assert updated_rows == 1

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [
            (1, "Alice", 31),
            (2, "Bob", 25),
            (3, "Charlie", 35),
        ]

    def test_update_multiple_columns(self) -> None:
        updated_rows = self.update_base.update(
            table_name=self.test_table,
            set_columns=["name", "age"],
            set_values=["Alicia", 31],
            where_columns=["id"],
            where_values=[1],
        )

        assert updated_rows == 1

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [
            (1, "Alicia", 31),
            (2, "Bob", 25),
            (3, "Charlie", 35),
        ]

    def test_update_multiple_where_conditions(self) -> None:
        updated_rows = self.update_base.update(
            table_name=self.test_table,
            set_columns=["age"],
            set_values=[36],
            where_columns=["name", "age"],
            where_values=["Charlie", 35],
        )

        assert updated_rows == 1

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [
            (1, "Alice", 30),
            (2, "Bob", 25),
            (3, "Charlie", 36),
        ]

    def test_update_without_where_conditions(self) -> None:
        updated_rows = self.update_base.update(
            table_name=self.test_table,
            set_columns=["age"],
            set_values=[40],
        )

        assert updated_rows == 3

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [
            (1, "Alice", 40),
            (2, "Bob", 40),
            (3, "Charlie", 40),
        ]

    def test_update_set_columns_values_length_mismatch(self) -> None:
        with pytest.raises(
            ValueError,
            match="set_columns and set_values must have the same length.",
        ):
            self.update_base.update(
                table_name=self.test_table,
                set_columns=["name", "age"],
                set_values=["Alicia"],
            )

    def test_update_where_columns_values_length_mismatch(self) -> None:
        with pytest.raises(
            ValueError,
            match="where_columns and where_values must have the same length.",
        ):
            self.update_base.update(
                table_name=self.test_table,
                set_columns=["age"],
                set_values=[31],
                where_columns=["name", "age"],
                where_values=["Alice"],
            )

    def test_update_no_matching_rows(self) -> None:
        updated_rows = self.update_base.update(
            table_name=self.test_table,
            set_columns=["age"],
            set_values=[40],
            where_columns=["name"],
            where_values=["David"],
        )

        assert updated_rows == 0

        self.cursor.execute(f"SELECT * FROM {self.test_table}")
        rows = self.cursor.fetchall()

        assert rows == [
            (1, "Alice", 30),
            (2, "Bob", 25),
            (3, "Charlie", 35),
        ]
