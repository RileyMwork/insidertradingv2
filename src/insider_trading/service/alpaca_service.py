import json
import logging
from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

import pandas as pd
from alpaca.trading import OrderSide, TimeInForce

from insider_trading.api._alpaca.alpaca_account import AlpacaAccount
from insider_trading.api._alpaca.alpaca_asset import AlpacaAsset
from insider_trading.api._alpaca.alpaca_market_data import AlpacaMarketData
from insider_trading.api._alpaca.alpaca_order import AlpacaOrder
from insider_trading.api._alpaca.alpaca_position import AlpacaPosition
from insider_trading.model._alpaca.account import Account
from insider_trading.model._alpaca.order import Order
from insider_trading.model._alpaca.position import Position
from insider_trading.model._alpaca.quote import Quote
from insider_trading.repository.alpaca.alpaca_repo import AlpacaRepo
from insider_trading.repository.db_connection import DbConnection


class AlpacaService:
    ORDER_DB_COLUMNS = [
        "alpaca_order_id",
        "client_order_id",
        "created_at",
        "updated_at",
        "submitted_at",
        "filled_at",
        "expired_at",
        "expires_at",
        "canceled_at",
        "failed_at",
        "replaced_at",
        "replaced_by",
        "replaces",
        "order_asset_id",
        "order_symbol",
        "order_asset_class",
        "notional",
        "order_qty",
        "filled_qty",
        "filled_avg_price",
        "order_class",
        "order_type",
        "type",
        "order_side",
        "time_in_force",
        "limit_price",
        "stop_price",
        "order_status",
        "extended_hours",
        "legs",
        "trail_percent",
        "trail_price",
        "hwm",
        "position_intent",
        "ratio_qty",
        "group_id",
        "group_role",
    ]

    POSITION_DB_COLUMNS = [
        "position_asset_class",
        "position_asset_id",
        "asset_marginable",
        "avg_entry_price",
        "avg_entry_swap_rate",
        "change_today",
        "cost_basis",
        "current_price",
        "exchange",
        "lastday_price",
        "market_value",
        "prev_swap_rate",
        "position_qty",
        "qty_available",
        "position_side",
        "swap_rate",
        "position_symbol",
        "unrealized_intraday_pl",
        "unrealized_intraday_plpc",
        "unrealized_pl",
        "unrealized_plpc",
        "usd",
    ]

    ACCOUNT_DB_COLUMNS = [
        "alpaca_account_id",
        "account_number",
        "status",
        "crypto_status",
        "crypto_tier",
        "currency",
        "buying_power",
        "effective_buying_power",
        "regt_buying_power",
        "non_marginable_buying_power",
        "cash",
        "accrued_fees",
        "pending_transfer_out",
        "pending_transfer_in",
        "trading_blocked",
        "transfers_blocked",
        "account_blocked",
        "trade_suspended_by_user",
        "shorting_enabled",
        "created_at",
        "multiplier",
        "equity",
        "last_equity",
        "long_market_value",
        "short_market_value",
        "position_market_value",
        "initial_margin",
        "maintenance_margin",
        "last_maintenance_margin",
        "sma",
        "options_buying_power",
        "options_approved_level",
        "options_trading_level",
        "balance_asof",
        "intraday_adjustments",
        "pending_reg_taf_fees",
    ]

    def __init__(self, api_key: str, secret_key: str, paper: bool = True) -> None:
        self.alpaca_account = AlpacaAccount(api_key, secret_key, paper)
        self.alpaca_asset = AlpacaAsset(api_key, secret_key, paper)
        self.alpaca_position = AlpacaPosition(api_key, secret_key, paper)
        self.alpaca_order = AlpacaOrder(api_key, secret_key, paper)
        self.alpaca_market_data = AlpacaMarketData(api_key, secret_key)

        self.connection = DbConnection().connect()
        self.alpaca_repo = AlpacaRepo(self.connection)
        self.logger = logging.getLogger(__name__)

    # ------------------------------------------------------------------
    # General conversion helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _sqlite_value(value: Any) -> Any:
        if isinstance(value, Enum):
            return value.value
        if isinstance(value, UUID):
            return str(value)
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, bool):
            return int(value)
        return value

    @staticmethod
    def _datetime_from_db(value: str | None) -> datetime | None:
        if value is None:
            return None
        return datetime.fromisoformat(value)

    @staticmethod
    def _decimal_from_db(value: str | None) -> Decimal | None:
        if value is None:
            return None
        return Decimal(value)

    @staticmethod
    def _uuid_from_db(value: str | None) -> UUID | None:
        if value is None:
            return None
        return UUID(value)

    # ------------------------------------------------------------------
    # Account
    # ------------------------------------------------------------------

    def get_account_info(self) -> Account:
        return self.alpaca_account.get_account()

    def insert_account_info(self) -> None:
        account = self.get_account_info()
        account_data = asdict(account)

        account_data["alpaca_account_id"] = account_data.pop("id")

        # Only insert columns defined in account_history.
        data = {
            column: self._sqlite_value(account_data[column])
            for column in self.ACCOUNT_DB_COLUMNS
            if column in account_data
        }

        self.alpaca_repo.insert_from_alpaca(
            table_name=self.alpaca_repo.account_history,
            data=data,
        )

        self.logger.info("Inserted account history.")

    def get_sorted_account_history(
        self,
        limit: int | None = None,
    ) -> pd.DataFrame:
        sql = f"SELECT * FROM {self.alpaca_repo.account_history} ORDER BY recorded_at DESC, id DESC"

        if limit is not None:
            if limit <= 0:
                raise ValueError("Limit must be greater than zero.")
            sql += f" LIMIT {limit}"

        rows, columns = self.alpaca_repo.select_base.select_raw(sql)
        account_history = pd.DataFrame(rows, columns=columns)

        if not account_history.empty:
            account_history["recorded_at"] = pd.to_datetime(account_history["recorded_at"])

        return account_history

    # ------------------------------------------------------------------
    # Quotes
    # ------------------------------------------------------------------

    def get_latest_stock_quote(self, symbol: str) -> Quote:
        return self.alpaca_market_data.get_latest_stock_quote(symbol)

    # ------------------------------------------------------------------
    # Positions
    # ------------------------------------------------------------------

    def get_position(self, ticker: str) -> Position:
        return self.alpaca_position.get_position(ticker)

    def get_all_positions(self) -> list[Position]:
        return self.alpaca_position.get_all_positions()

    def _position_to_db(self, position: Position) -> dict[str, Any]:
        position_data = asdict(position)

        data = {
            "position_asset_class": position_data["asset_class"],
            "position_asset_id": position_data["asset_id"],
            "asset_marginable": position_data["asset_marginable"],
            "avg_entry_price": position_data["avg_entry_price"],
            "avg_entry_swap_rate": position_data["avg_entry_swap_rate"],
            "change_today": position_data["change_today"],
            "cost_basis": position_data["cost_basis"],
            "current_price": position_data["current_price"],
            "exchange": position_data["exchange"],
            "lastday_price": position_data["lastday_price"],
            "market_value": position_data["market_value"],
            "prev_swap_rate": position_data["prev_swap_rate"],
            "position_qty": position_data["qty"],
            "qty_available": position_data["qty_available"],
            "position_side": position_data["side"],
            "swap_rate": position_data["swap_rate"],
            "position_symbol": position_data["symbol"],
            "unrealized_intraday_pl": position_data["unrealized_intraday_pl"],
            "unrealized_intraday_plpc": position_data["unrealized_intraday_plpc"],
            "unrealized_pl": position_data["unrealized_pl"],
            "unrealized_plpc": position_data["unrealized_plpc"],
            "usd": position_data["usd"],
        }

        return {column: self._sqlite_value(value) for column, value in data.items()}

    def insert_position(
        self,
        position: Position,
        order: Order,
        table: str,
    ) -> None:
        if table not in (
            self.alpaca_repo.active_position,
            self.alpaca_repo.position_history,
        ):
            raise ValueError(f"Unsupported position table: {table}")

        data = {
            **self._order_to_db(order),
            **self._position_to_db(position),
        }

        self.alpaca_repo.insert_from_alpaca(
            table_name=table,
            data=data,
        )

        self.logger.info(
            "Inserted %s position into %s.",
            position.symbol,
            table,
        )

    def insert_position_into_position_history(
        self,
        position: Position,
        order: Order,
    ) -> None:
        self.insert_position(
            position,
            order,
            self.alpaca_repo.position_history,
        )

    def insert_position_into_active_positions(
        self,
        position: Position,
        order: Order,
    ) -> None:
        self.insert_position(
            position,
            order,
            self.alpaca_repo.active_position,
        )

    def delete_all_from_active_positions(self) -> None:
        self.alpaca_order.client.close_all_positions()
        self.alpaca_repo.delete_all(self.alpaca_repo.active_position)
        self.logger.info("Deleted all active positions.")

    # ------------------------------------------------------------------
    # Orders
    # ------------------------------------------------------------------

    def _order_to_db(self, order: Order) -> dict[str, Any]:
        order_data = asdict(order)

        data = {
            "alpaca_order_id": order_data["id"],
            "client_order_id": order_data["client_order_id"],
            "created_at": order_data["created_at"],
            "updated_at": order_data["updated_at"],
            "submitted_at": order_data["submitted_at"],
            "filled_at": order_data["filled_at"],
            "expired_at": order_data["expired_at"],
            "expires_at": order_data["expires_at"],
            "canceled_at": order_data["canceled_at"],
            "failed_at": order_data["failed_at"],
            "replaced_at": order_data["replaced_at"],
            "replaced_by": order_data["replaced_by"],
            "replaces": order_data["replaces"],
            "order_asset_id": order_data["asset_id"],
            "order_symbol": order_data["symbol"],
            "order_asset_class": order_data["asset_class"],
            "notional": order_data["notional"],
            "order_qty": order_data["qty"],
            "filled_qty": order_data["filled_qty"],
            "filled_avg_price": order_data["filled_avg_price"],
            "order_class": order_data["order_class"],
            "order_type": order_data["order_type"],
            "type": order_data["type"],
            "order_side": order_data["side"],
            "time_in_force": order_data["time_in_force"],
            "limit_price": order_data["limit_price"],
            "stop_price": order_data["stop_price"],
            "order_status": order_data["status"],
            "extended_hours": order_data["extended_hours"],
            "legs": (
                json.dumps(order_data["legs"], default=str)
                if order_data["legs"] is not None
                else None
            ),
            "trail_percent": order_data["trail_percent"],
            "trail_price": order_data["trail_price"],
            "hwm": order_data["hwm"],
            "position_intent": order_data["position_intent"],
            "ratio_qty": order_data["ratio_qty"],
            "group_id": order_data["group_id"],
            "group_role": order_data["group_role"],
        }

        return {column: self._sqlite_value(value) for column, value in data.items()}

    def _order_from_json(self, data: dict[str, Any]) -> Order:
        data = data.copy()

        for field in (
            "id",
            "asset_id",
            "replaced_by",
            "replaces",
            "group_id",
        ):
            data[field] = self._uuid_from_db(data[field])

        for field in (
            "created_at",
            "updated_at",
            "submitted_at",
            "filled_at",
            "expired_at",
            "expires_at",
            "canceled_at",
            "failed_at",
            "replaced_at",
        ):
            data[field] = self._datetime_from_db(data[field])

        for field in (
            "notional",
            "qty",
            "filled_qty",
            "filled_avg_price",
            "limit_price",
            "stop_price",
            "trail_percent",
            "trail_price",
            "hwm",
            "ratio_qty",
        ):
            data[field] = self._decimal_from_db(data[field])

        if data["legs"] is not None:
            data["legs"] = [self._order_from_json(leg) for leg in data["legs"]]

        data["extended_hours"] = bool(data["extended_hours"])

        return Order(**data)

    def _order_from_db(self, row: tuple[Any, ...]) -> Order:
        if len(row) != len(self.ORDER_DB_COLUMNS):
            raise ValueError("Pending order row does not match the expected column count.")

        order_data = dict(zip(self.ORDER_DB_COLUMNS, row, strict=True))

        legs_data = json.loads(order_data["legs"]) if order_data["legs"] is not None else None

        order_data["id"] = order_data.pop("alpaca_order_id")
        order_data["asset_id"] = order_data.pop("order_asset_id")
        order_data["symbol"] = order_data.pop("order_symbol")
        order_data["asset_class"] = order_data.pop("order_asset_class")
        order_data["qty"] = order_data.pop("order_qty")
        order_data["side"] = order_data.pop("order_side")
        order_data["status"] = order_data.pop("order_status")
        order_data["legs"] = legs_data

        return self._order_from_json(order_data)

    def insert_order_into_pending_orders(self, order: Order) -> None:
        self.alpaca_repo.insert_from_alpaca(
            table_name=self.alpaca_repo.pending_order,
            data=self._order_to_db(order),
        )

        self.logger.info(
            "Inserted pending order %s.",
            order.client_order_id,
        )

    def get_order(self, client_order_id: str) -> Order | None:
        rows = self.alpaca_repo.select_by_client_order_id(
            table_name=self.alpaca_repo.pending_order,
            client_order_id=client_order_id,
        )

        if not rows:
            self.logger.info(
                "No pending order found for client order ID %s.",
                client_order_id,
            )
            return None

        order = self._order_from_db(rows[0])

        self.logger.info(
            "Retrieved pending order %s.",
            client_order_id,
        )

        return order

    def get_exit_order_by_client_id(self, client_order_id: str) -> Order:
        alpaca_order = self.alpaca_order.get_alpaca_order_by_client_id(client_order_id)

        return Order.from_alpaca(alpaca_order)

    def delete_all_from_pending_orders(self) -> None:
        self.alpaca_repo.delete_all(self.alpaca_repo.pending_order)
        self.logger.info("Deleted all pending orders.")

    def delete_by_client_order_id(self, table_name: str, client_order_id: str) -> int:
        deleted = self.alpaca_repo.delete_by_client_order_id(table_name, client_order_id)
        self.logger.info(f"Deleted {deleted} orders")
        return deleted

    # ------------------------------------------------------------------
    # ORDER
    # ------------------------------------------------------------------
    
    def place_market_order(
            self,
            ticker: str,
            qty: str,
            side: OrderSide,
            time_in_force: TimeInForce,
            client_order_id: str,
        ) -> Order:
            order = self.alpaca_order.market_order(
                ticker=ticker,
                qty=qty,
                side=side,
                time_in_force=time_in_force,
                client_order_id=client_order_id,
            )
    
            self.logger.info(
                "Placed market order %s for %s.",
                client_order_id,
                ticker,
            )
    
            return order

    def place_limit_order(
        self,
        ticker: str,
        qty: str,
        side: OrderSide,
        time_in_force: TimeInForce,
        limit_price: str,
        client_order_id: str,
    ) -> Order:
        order = self.alpaca_order.limit_order(
            ticker=ticker,
            qty=qty,
            side=side,
            time_in_force=time_in_force,
            limit_price=limit_price,
            client_order_id=client_order_id,
        )

        self.logger.info(
            "Placed limit order %s for %s.",
            client_order_id,
            ticker,
        )

        return order
    
    def place_oco_order(
            self,
            ticker: str,
            qty: str,
            side: OrderSide,
            time_in_force: TimeInForce,
            take_profit_price: str,
            stop_loss_price: str,
            client_order_id: str,
        ) -> Order:
            order = self.alpaca_order.oco_order(
                ticker=ticker,
                qty=qty,
                side=side,
                time_in_force=time_in_force,
                take_profit_price=take_profit_price,
                stop_loss_price=stop_loss_price,
                client_order_id=client_order_id,
            )
    
            self.logger.info(
                "Placed oco order %s for %s.",
                client_order_id,
                ticker,
            )
    
            return order
    
    def place_bracket_order(self, 
                ticker: str,
                qty: str,
                side: OrderSide,
                time_in_force: TimeInForce,
                limit_price: str,
                take_profit_price: str,
                stop_loss_price: str,
                client_order_id: str | None = None,
            ) -> Order:
        order = self.alpaca_order.bracket_order(
                    ticker=ticker,
                    qty=qty,
                    side=side,
                    time_in_force=time_in_force,
                    limit_price=limit_price,
                    take_profit_price=take_profit_price,
                    stop_loss_price=stop_loss_price,
                    client_order_id=client_order_id,)
        
        self.logger.info(
                    "Placed bracket order %s for %s",
                    client_order_id,
                    ticker,
                )
        self.logger.info(f"SIDE: {side}    |    LIMIT PRICE: {limit_price}   |   TAKE PROFIT PRICE: {take_profit_price}  |   STOP LOSS PRICE: {stop_loss_price}")  # noqa: E501
        return order

    def delete_active_position_by_symbol(self, symbol: str) -> None:
        cursor = self.connection.cursor()

        cursor.execute(
            f"""
            DELETE FROM {self.alpaca_repo.active_position}
            WHERE position_symbol = ?
            """,
            (symbol,),
        )

        self.connection.commit()

        self.logger.info(
            "Deleted %s active position(s) for %s.",
            cursor.rowcount,
            symbol,
        )
        
    def get_latest_trade_price(self, symbol: str) -> Decimal:
        return self.alpaca_market_data.get_latest_trade_price(symbol)

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def close(self) -> None:
        self.connection.close()
        self.logger.info("Closed Alpaca database connection.")
