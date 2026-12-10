
import logging
import time
import uuid
from dataclasses import asdict

import pandas as pd
from alpaca.trading import OrderSide, TimeInForce

from insider_trading.model._alpaca.account import Account
from insider_trading.model._alpaca.order import Order
from insider_trading.model._alpaca.position import Position
from insider_trading.model._alpaca.quote import Quote
from insider_trading.service.alpaca_service import AlpacaService
from insider_trading.service.edgar_service import EdgarService


class MainController:
    def __init__(self, alpaca_api_key: str, alpaca_secret_key: str) -> None:
        self.alpaca_service = AlpacaService(api_key=alpaca_api_key, secret_key=alpaca_secret_key)
        self.edgar_service = EdgarService()
        self.logger = logging.getLogger(__name__)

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
    
    def place_limit_order(self, ticker: str, qty: str, side: OrderSide, time_in_force: TimeInForce, limit_price: str, entry: bool = True) -> Order:  # noqa: E501
            unique_id = str(uuid.uuid4())
            client_order_id = unique_id + "entry" if entry else "exit"
            order = self.alpaca_service.place_limit_order(ticker, qty, side, time_in_force, limit_price, client_order_id)  # noqa: E501
            self.alpaca_service.insert_order_into_pending_orders(order)
            return order
            
        
    def monitor_order_until_filled(
        self,
        order: Order,
        poll: int = 60,
        max_retries: int = 30,
    ) -> bool:
        retries = 0

        while order.status not in ["filled", "canceled", "expired"] and retries < max_retries:
            logging.info(
                "Monitoring entry order %s. Status: %s. Attempt: %s/%s",
                order.client_order_id,
                order.status,
                retries + 1,
                max_retries,
            )

            time.sleep(poll)

            orders = self.alpaca_service.alpaca_order.get_orders(
                order.symbol,
                order.client_order_id,
            )

            if not orders:
                logging.warning("Unable to find order %s", order.client_order_id)
                retries += 1
                continue

            order = orders[0]
            retries += 1

        if order.status == "filled":
            logging.info("Entry order %s successfully filled.", order.client_order_id)
            self.alpaca_service.delete_by_client_order_id(self.alpaca_service.alpaca_repo.pending_order, order.client_order_id)  # noqa: E501
            position = self.alpaca_service.get_position(order.symbol if order.symbol else "")
            self.alpaca_service.insert_position_into_active_positions(position, order)
            self.alpaca_service.insert_position_into_position_history(position, order)
            return True

        logging.warning(
            "Entry order %s did not fill. Final status: %s",
            order.client_order_id,
            order.status,
        )

        return False
    
    def monitor_active_positions(self) -> None:
        positions = self.alpaca_service.get_all_positions()

        if len(positions) == 0:
            logging.info("No active positions found. Clearing active positions table.")
            self.alpaca_service.delete_all_from_active_positions()
            
    def update_account_history(self) -> Account:
        account_info = self.alpaca_service.get_account_info()
        self.alpaca_service.insert_account_info()
        return account_info