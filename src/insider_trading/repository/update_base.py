import logging
import sqlite3
from typing import Any

from insider_trading.repository.db_connection import DbConnection


class UpdateBase(DbConnection):
    def __init__(self, conn: sqlite3.Connection | None = None) -> None:
        super().__init__(conn)
        self.logger = logging.getLogger(__name__)

    def update(
        self,
        table_name: str,
        set_columns: list[str],
        set_values: list[Any],
        where_columns: list[str] | None = None,
        where_values: list[Any] | None = None,
    ) -> int:
        if where_columns is None:
            where_columns = []

        if where_values is None:
            where_values = []

        if len(set_columns) != len(set_values):
            raise ValueError("set_columns and set_values must have the same length.")

        if len(where_columns) != len(where_values):
            raise ValueError("where_columns and where_values must have the same length.")

        cursor = self.conn.cursor()

        set_clause = ", ".join([f"{col} = ?" for col in set_columns])
        if where_columns:
            where_clause = "WHERE " + " AND ".join([f"{col} = ?" for col in where_columns])
        else:
            where_clause = ""

        statement = f"UPDATE {table_name} SET {set_clause} {where_clause}"

        try:
            self.logger.debug(
                "Executing SQL: %s | Set Values: %s | Where Values: %s",
                statement,
                set_values,
                where_values,
            )
            cursor.execute(statement, set_values + where_values)
            self.conn.commit()
            return cursor.rowcount
        except sqlite3.Error as e:
            self.logger.error("Error executing SQL: %s", e)
            raise
