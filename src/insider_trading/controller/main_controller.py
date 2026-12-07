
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

    def place_limit_order(
        self,
        ticker: str,
        qty: str,
        side: OrderSide,
        time_in_force: TimeInForce,
        limit_price: str,
        client_order_id: str,
    ) -> Order:
        order = self.alpaca_service.place_limit_order(
            ticker=ticker,
            qty=qty,
            side=side,
            time_in_force=time_in_force,
            limit_price=limit_price,
            client_order_id=client_order_id,
        )
        return order

    def place_limit_order_and_save(
        self,
        ticker: str,
        qty: str,
        side: OrderSide,
        time_in_force: TimeInForce,
        limit_price: str,
    ) -> Order:

        side_str = "buy" if side == OrderSide.BUY else "sell"

        client_order_id_str = str(uuid.uuid4()) + side_str
        
        order = self.place_limit_order(
            ticker=ticker,
            qty=qty,
            side=side,
            time_in_force=time_in_force,
            limit_price=limit_price,
            client_order_id=client_order_id_str,
        )

        self.alpaca_service.insert_order_into_pending_orders(order)
        
        return order

    def monitor_order_status(
        self,
        order: Order,
        poll_interval: float = 60,
        max_retries: int = 10,
    ) -> Order:
        retries = 0
    
        while retries < max_retries:
            updated_order = self.alpaca_service.get_order(
                order.client_order_id
            )
    
            if updated_order is None:
                self.logger.warning(
                    "Order %s was not found. Retry %s of %s.",
                    order.client_order_id,
                    retries + 1,
                    max_retries,
                )
    
            elif updated_order.status == "filled":
                if updated_order.symbol is None:
                    self.logger.error(
                        "Filled order %s has no symbol.",
                        updated_order.client_order_id,
                    )
                    return updated_order
    
                position = self.alpaca_service.get_position(
                    updated_order.symbol
                )
    
                if position is None:
                    self.logger.warning(
                        "No position found for filled order %s (%s).",
                        updated_order.client_order_id,
                        updated_order.symbol,
                    )
                else:
                    self.alpaca_service.insert_position_into_active_positions(
                        position,
                        updated_order,
                    )
    
                return updated_order
    
            elif updated_order.status in ["canceled", "rejected", "expired"]:
                self.logger.warning(
                    "Order %s ended with status %s.",
                    updated_order.client_order_id,
                    updated_order.status,
                )
                return updated_order
    
            time.sleep(poll_interval)
            retries += 1
    
        raise TimeoutError(
            f"Order {order.client_order_id} did not reach a final "
            f"status after {max_retries} retries."
        )


    

    