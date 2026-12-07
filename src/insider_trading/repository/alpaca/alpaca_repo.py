import logging
import sqlite3
from typing import Any

import pandas as pd

from insider_trading.repository.db_connection import DbConnection
from insider_trading.repository.delete_base import DeleteBase
from insider_trading.repository.insert_base import InsertBase
from insider_trading.repository.select_base import SelectBase
from insider_trading.repository.update_base import UpdateBase


class AlpacaRepo(DbConnection):
    def __init__(self, connection: sqlite3.Connection) -> None:
        super().__init__(connection)

        self.logger = logging.getLogger(__name__)

        self.select_base = SelectBase(connection)
        self.insert_base = InsertBase(connection)
        self.update_base = UpdateBase(connection)
        self.delete_base = DeleteBase(connection)

        self.account_history = "account_history"
        self.active_position = "active_position"
        self.pending_order = "pending_order"
        self.position_history = "position_history"

    def select_by_client_order_id(self, table_name: str, client_order_id: str) -> list[tuple[Any, ...]]:  # noqa: E501
        where_columns = ["client_order_id"]
        where_values = [client_order_id]
        return self.select_base.select(table_name=table_name, select_columns=["*"], where_columns=where_columns, where_values=where_values)  # noqa: E501

    
    def insert_from_alpaca(self, table_name: str, data: Any) -> int | None:
        if isinstance(data, pd.DataFrame):
            data = data.to_dict(orient="records")
    
        if isinstance(data, list):
            if not data:
                self.logger.warning("No data to insert into %s", table_name)
                return 0
    
            columns = list(data[0].keys())
            values = [
                tuple(record[column] for column in columns)
                for record in data
            ]
    
            return self.insert_base.insert(
                table_name=table_name,
                columns=columns,
                values=values,
            )
    
        raise ValueError(
            "Data must be a pandas DataFrame or a list of dictionaries."
        )

    def update_from_alpaca(
        self,
        table_name: str,
        data: Any,
        where_columns: list[str],
        where_values: list[Any],
    ) -> int:
        if isinstance(data, pd.DataFrame):
            data = data.to_dict(orient="records")

        if isinstance(data, list):
            if not data:
                self.logger.warning("No data to update in %s", table_name)
                return 0

            if len(data) > 1:
                raise ValueError("Only one record can be updated at a time.")

            columns = list(data[0].keys())
            values = [data[0][column] for column in columns]

            return self.update_base.update(
                table_name=table_name,
                set_columns=columns,
                set_values=values,
                where_columns=where_columns,
                where_values=where_values,
            )

        raise ValueError(
            "Data must be a pandas DataFrame or a list of dictionaries."
        )

    def delete_all(self, table_name: str) -> int:
        return self.delete_base.delete_all(table_name=table_name)

