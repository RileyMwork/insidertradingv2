import logging
import sqlite3
from typing import Any

from insider_trading.repository.db_connection import DbConnection


class DeleteBase(DbConnection):
    def __init__(self, conn: sqlite3.Connection | None = None) -> None:
        super().__init__(conn)
        self.logger = logging.getLogger(__name__)

    def delete(
        self,
        table_name: str,
        where_columns: list[str] | None = None,
        where_values: list[Any] | None = None,
    ) -> int:
        if where_columns is None:
            where_columns = []

        if where_values is None:
            where_values = []

        if len(where_columns) != len(where_values):
            raise ValueError("where_columns and where_values must have the same length.")

        cursor = self.conn.cursor()

        if where_columns:
            where_clause = "WHERE " + " AND ".join([f"{col} = ?" for col in where_columns])
        else:
            where_clause = ""

        statement = f"DELETE FROM {table_name} {where_clause}"

        try:
            self.logger.debug(
                "Executing SQL: %s | Values: %s",
                statement,
                where_values,
            )
            cursor.execute(statement, where_values)
            self.conn.commit()
            return cursor.rowcount
        except sqlite3.Error as e:
            self.logger.error("Error executing SQL: %s", e)
            raise

    def delete_all(self, table_name: str) -> int:
        cursor = self.conn.cursor()
        statement = f"DELETE FROM {table_name}"

        try:
            self.logger.debug("Executing SQL: %s", statement)
            cursor.execute(statement)
            self.conn.commit()
            return cursor.rowcount
        except sqlite3.Error as e:
            self.logger.error("Error executing SQL: %s", e)
            raise
