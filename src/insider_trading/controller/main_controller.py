import logging
import time
import uuid
from dataclasses import asdict
from datetime import timedelta
from decimal import Decimal

import pandas as pd
from alpaca.trading import OrderSide, TimeInForce
from alpaca.trading.models import Clock

from insider_trading.model._alpaca.account import Account
from insider_trading.model._alpaca.order import Order
from insider_trading.model._alpaca.position import Position
from insider_trading.model._alpaca.quote import Quote
from insider_trading.service.alpaca_service import AlpacaService
from insider_trading.service.edgar_service import EdgarService


class MainController:
    def __init__(self, alpaca_api_key: str, alpaca_secret_key: str, paper: bool = True) -> None:
        self.alpaca_service = AlpacaService(alpaca_api_key, alpaca_secret_key, paper)
        self.edgar_service = EdgarService()
        self.logger = logging.getLogger(__name__)

        self.fake_position = Position(
            asset_class="FAKE",
            asset_id=uuid.UUID("12345678-1234-5678-1234-567812345678"),
            asset_marginable=True,
            avg_entry_price=Decimal("1"),
            avg_entry_swap_rate=None,
            change_today=Decimal("1"),
            cost_basis=Decimal("1"),
            current_price=Decimal("1"),
            exchange="FAKE",
            lastday_price=Decimal("1"),
            market_value=Decimal("1"),
            prev_swap_rate=None,
            qty=Decimal("1"),
            qty_available=Decimal("1"),
            side="FAKE",
            swap_rate=None,
            symbol="FAKE",
            unrealized_intraday_pl=Decimal("1"),
            unrealized_intraday_plpc=Decimal("1"),
            unrealized_pl=Decimal("1"),
            unrealized_plpc=Decimal("1"),
            usd=None,
        )

    def get_latest_insider_transactions(self) -> pd.DataFrame:
        data = self.edgar_service.fetch_and_store_latest_forms()
        if (data is None) or (data["transactions"].empty):
            transactions = self.edgar_service.retrieve_latest_transactions()
            return transactions
        df = pd.DataFrame(data["transactions"])
        self.edgar_service.close()
        return df

    def get_latest_stock_quote(self, symbol: str) -> Quote:
        quote = self.alpaca_service.get_latest_stock_quote(symbol)
        return quote

    def get_latest_trade_price(self, symbol: str) -> Decimal:
        return self.alpaca_service.get_latest_trade_price(symbol)

    def get_account_info(self) -> Account:
        account_info = self.alpaca_service.get_account_info()
        return account_info

    def save_account_info(self) -> None:
        self.alpaca_service.insert_account_info()

    def get_account_history(self) -> pd.DataFrame:
        account_history = self.alpaca_service.get_sorted_account_history()
        return account_history

    def get_position(self, symbol: str) -> Position:
        position = self.alpaca_service.get_position(symbol)
        return position

    def get_all_positions(self) -> pd.DataFrame:
        positions = self.alpaca_service.get_all_positions()
        positions_df = pd.DataFrame([asdict(position) for position in positions])
        return positions_df

    def get_unique_id(self) -> str:
        return str(uuid.uuid4())
    
    def place_market_order(
        self,
        ticker: str,
        qty: str,
        side: OrderSide,
        time_in_force: TimeInForce,
        unique_id: str,
        entry: bool = True,
    ) -> Order:  # noqa: E501
        client_order_id = unique_id + ("_entry" if entry else "_exit")
        order = self.alpaca_service.place_market_order(
            ticker, qty, side, time_in_force, client_order_id
        )  # noqa: E501
        self.alpaca_service.insert_order_into_pending_orders(order)
        return order
    
    def place_oco_order(
            self,
            ticker: str,
            qty: str,
            side: OrderSide,
            time_in_force: TimeInForce,
            take_profit_price: str,
            stop_loss_price: str,
            unique_id: str,
            entry: bool = False,
        ) -> Order:  # noqa: E501
            client_order_id = unique_id + ("_entry" if entry else "_exit")
            order = self.alpaca_service.place_oco_order(
                ticker, qty, side, time_in_force, take_profit_price, stop_loss_price, client_order_id  # noqa: E501
            )  # noqa: E501
            self.alpaca_service.insert_order_into_pending_orders(order)
            return order

    def place_limit_order(
        self,
        ticker: str,
        qty: str,
        side: OrderSide,
        time_in_force: TimeInForce,
        limit_price: str,
        unique_id: str,
        entry: bool = True,
    ) -> Order:  # noqa: E501
        client_order_id = unique_id + ("_entry" if entry else "_exit")
        order = self.alpaca_service.place_limit_order(
            ticker, qty, side, time_in_force, limit_price, client_order_id
        )  # noqa: E501
        self.alpaca_service.insert_order_into_pending_orders(order)
        return order
    
    def place_bracket_order(
            self,
            ticker: str,
            qty: str,
            side: OrderSide,
            time_in_force: TimeInForce,
            limit_price: str,
            take_profit_price: str,
            stop_loss_price: str,
            unique_id: str,
        ) -> Order:  # noqa: E501
            # client_order_id = unique_id + ("_entry" if entry else "_exit")
            order = self.alpaca_service.place_bracket_order(
                ticker, qty, side, time_in_force, limit_price, take_profit_price, stop_loss_price, unique_id  # noqa: E501
            )  # noqa: E501
            self.alpaca_service.insert_order_into_pending_orders(order)
            return order

    def monitor_order_until_filled(
        self,
        order: Order,
        poll: int = 6,
        max_retries: int = 300,
    ) -> bool:
        retries = 0
        terminal_statuses = ["filled", "canceled", "expired", "rejected"]

        while order.status not in terminal_statuses and retries < max_retries:
            self.logger.info(
                "Monitoring %s order %s. Status: %s. Attempt: %s/%s",
                order.side.upper(),
                order.client_order_id,
                order.status,
                retries + 1,
                max_retries,
            )

            time.sleep(poll)

            order = self.alpaca_service.alpaca_order.get_order_by_client_id(order.client_order_id)

            retries += 1

        if order.status != "filled":
            self.logger.warning(
                "Order %s did not fill. Final status: %s",
                order.client_order_id,
                order.status,
            )
            return False

        self.logger.info(
            "%s order %s successfully filled.",
            order.side.upper(),
            order.client_order_id,
        )

        self.alpaca_service.delete_by_client_order_id(
            self.alpaca_service.alpaca_repo.pending_order,
            order.client_order_id,
        )

        if "_entry" in order.client_order_id:
            position = self.alpaca_service.get_position(order.symbol if order.symbol else "")

            self.alpaca_service.insert_position_into_active_positions(position, order)

            self.alpaca_service.insert_position_into_position_history(position, order)

        elif "_exit" in order.client_order_id:
            exit_order = self.alpaca_service.get_exit_order_by_client_id(order.client_order_id)

            self.alpaca_service.insert_position_into_position_history(
                self.fake_position, exit_order
            )

            self.alpaca_service.delete_active_position_by_symbol(
                order.symbol if order.symbol else ""
            )

        return True
    
    def monitor_oco_order_until_filled(
        self,
        order: Order,
        poll: int = 60
    ) -> bool:
        retries = 0
        terminal_statuses = ["filled", "canceled", "expired", "rejected"]

        while order.status not in terminal_statuses:
            self.logger.info(
                "Monitoring %s order %s. Status: %s. Attempt: %s/%s",
                order.side.upper(),
                order.client_order_id,
                order.status,
                retries + 1,
            )

            time.sleep(poll)

            order = self.alpaca_service.alpaca_order.get_order_by_client_id(order.client_order_id)

            retries += 1

        if order.status != "filled":
            self.logger.warning(
                "Order %s did not fill. Final status: %s",
                order.client_order_id,
                order.status,
            )
            return False

        self.logger.info(
            "%s order %s successfully filled.",
            order.side.upper(),
            order.client_order_id,
        )

        if self.close_if_day_ends():

            exit_order = self.alpaca_service.get_exit_order_by_client_id(
                order.client_order_id
            )

            if exit_order is not None:
                self.alpaca_service.insert_position_into_position_history(
                    self.fake_position,
                    exit_order,
                )

            self.alpaca_service.alpaca_order.client.cancel_orders()

            self.alpaca_service.alpaca_order.client.close_all_positions()

            self.alpaca_service.delete_active_position_by_symbol(
                order.symbol if order.symbol else ""
            )

            return False

        self.alpaca_service.delete_by_client_order_id(
                    self.alpaca_service.alpaca_repo.pending_order,
                    order.client_order_id,
                )
        return True
    
    def close_if_day_ends(self) -> bool:
        market_clock = self.alpaca_service.alpaca_order.client.get_clock()
    
        if isinstance(market_clock, Clock):
            next_close = market_clock.next_close
            now = market_clock.timestamp
        else:
            next_close = market_clock["next_close"]
            now = market_clock["timestamp"]
    
        before_close = next_close - timedelta(minutes=10)
    
        return now >= before_close

    def monitor_active_positions(self) -> None:
        positions = self.alpaca_service.get_all_positions()

        if len(positions) == 0:
            logging.info("No active positions found. Clearing active positions table.")
            self.alpaca_service.delete_all_from_active_positions()

    def delete_pending_orders(self) -> None:
        self.alpaca_service.delete_all_from_pending_orders()

    def delete_active_positions(self) -> None:
        self.alpaca_service.delete_all_from_active_positions()

    def update_account_history(self) -> Account:
        account_info = self.alpaca_service.get_account_info()
        self.alpaca_service.insert_account_info()
        return account_info
