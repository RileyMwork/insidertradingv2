import logging
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from alpaca.trading.enums import OrderClass, OrderSide, TimeInForce
from alpaca.trading.models import Order as AlpacaOrderModel
from alpaca.trading.requests import (
    LimitOrderRequest,
    MarketOrderRequest,
    StopLossRequest,
    TakeProfitRequest,
)

from insider_trading.api._alpaca.alpaca_api_base import AlpacaApiBase
from insider_trading.model._alpaca.order import Order


class AlpacaOrder(AlpacaApiBase):
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        paper: bool = True,
    ) -> None:
        super().__init__(api_key, api_secret, paper)
        self.logger = logging.getLogger(__name__)
        
    def market_order(
        self,
        ticker: str,
        qty: str,
        side: OrderSide,
        time_in_force: TimeInForce,
        client_order_id: str | None = None) -> Order:
        
        self.logger.info(
                    "Submitting %s market order for %s",
                    side,
                    ticker,
                )
        
        try:
            request = MarketOrderRequest(
                symbol=ticker,
                qty=Decimal(qty),
                side=side,
                time_in_force=time_in_force,
                client_order_id=client_order_id,
            )

            response = self.client.submit_order(request)

            if not isinstance(response, AlpacaOrderModel):
                raise TypeError("Expected an Alpaca Order object")

            converted_order = Order.from_alpaca(response)

            self.logger.info(
                "Successfully submitted order %s (client ID: %s)",
                converted_order.id,
                converted_order.client_order_id,
            )

            return converted_order

        except Exception:
            self.logger.exception("Failed to submit limit order for %s", ticker)
            raise
        
    def oco_order(
            self,
            ticker: str,
            qty: str,
            side: OrderSide,
            time_in_force: TimeInForce,
            take_profit_price: str,
            stop_loss_price: str,
            client_order_id: str | None = None) -> Order:
            
            self.logger.info(
                        "Submitting %s OCO order for %s",
                        side,
                        ticker,
                    )
            
            try:
                request = LimitOrderRequest(
                    symbol=ticker,
                    qty=Decimal(qty),
                    side=side,
                    time_in_force=time_in_force,
                    order_class=OrderClass.OCO,
                        take_profit=TakeProfitRequest(
                            limit_price=float(take_profit_price)
                        ),
                        stop_loss=StopLossRequest(
                            stop_price=float(stop_loss_price)
                        ),
                    client_order_id=client_order_id,
                )
    
                response = self.client.submit_order(request)
    
                if not isinstance(response, AlpacaOrderModel):
                    raise TypeError("Expected an Alpaca Order object")
    
                converted_order = Order.from_alpaca(response)
    
                self.logger.info(
                    "Successfully submitted order %s (client ID: %s)",
                    converted_order.id,
                    converted_order.client_order_id,
                )
                self.logger.info(
                    "Stop Loss: %s  |   Take Profit: %s",
                    stop_loss_price,
                    take_profit_price
                )
    
                return converted_order
    
            except Exception:
                self.logger.exception("Failed to submit limit order for %s", ticker)
                raise
        

    def limit_order(
        self,
        ticker: str,
        qty: str,
        side: OrderSide,
        time_in_force: TimeInForce,
        limit_price: str,
        client_order_id: str | None = None,
    ) -> Order:
        self.logger.info(
            "Submitting %s limit order for %s",
            side,
            ticker,
        )

        try:
            request = LimitOrderRequest(
                symbol=ticker,
                qty=Decimal(qty),
                side=side,
                time_in_force=time_in_force,
                limit_price=Decimal(limit_price),
                client_order_id=client_order_id,
            )

            response = self.client.submit_order(request)

            if not isinstance(response, AlpacaOrderModel):
                raise TypeError("Expected an Alpaca Order object")

            converted_order = Order.from_alpaca(response)

            self.logger.info(
                "Successfully submitted order %s (client ID: %s)",
                converted_order.id,
                converted_order.client_order_id,
            )

            return converted_order

        except Exception:
            self.logger.exception("Failed to submit limit order for %s", ticker)
            raise
        
    def bracket_order(
            self,
            ticker: str,
            qty: str,
            side: OrderSide,
            time_in_force: TimeInForce,
            limit_price: str,
            take_profit_price: str,
            stop_loss_price: str,
            client_order_id: str | None = None,
        ) -> Order:
            self.logger.info(
                "Submitting %s limit order for %s",
                side,
                ticker,
            )
    
            try:
                request = LimitOrderRequest(
                symbol=ticker,
                qty=qty,
                side=side,
                time_in_force=time_in_force,
                limit_price=limit_price,  
                order_class=OrderClass.BRACKET,
                take_profit=TakeProfitRequest(
                    limit_price=float(take_profit_price)
                ),
                stop_loss=StopLossRequest(
                    stop_price=float(stop_loss_price)
                ),
                client_order_id=client_order_id
            )
    
                response = self.client.submit_order(request)
    
                if not isinstance(response, AlpacaOrderModel):
                    raise TypeError("Expected an Alpaca Order object")
    
                converted_order = Order.from_alpaca(response)
    
                self.logger.info(
                    "Successfully submitted order %s (client ID: %s)",
                    converted_order.id,
                    converted_order.client_order_id,
                )
    
                return converted_order
    
            except Exception:
                self.logger.exception("Failed to submit limit order for %s", ticker)
                raise

    def get_orders(
        self,
        symbol: str | None = None,
        client_order_id: str | None = None,
    ) -> list[Order]:
        self.logger.info(
            "Retrieving orders (symbol=%s, client_order_id=%s)",
            symbol,
            client_order_id,
        )

        try:
            response = self.client.get_orders()

            if not isinstance(response, list):
                raise TypeError("Expected a list of Alpaca Order objects")

            orders = [
                Order.from_alpaca(order)
                for order in response
                if isinstance(order, AlpacaOrderModel)
            ]

            if len(orders) != len(response):
                raise TypeError("Unexpected object in Alpaca orders response")

            if symbol is not None:
                orders = [
                    order
                    for order in orders
                    if order.symbol is not None and order.symbol.upper() == symbol.upper()
                ]

            if client_order_id is not None:
                orders = [order for order in orders if order.client_order_id == client_order_id]

            self.logger.info("Retrieved %d matching orders", len(orders))

            return orders

        except Exception:
            self.logger.exception("Failed to retrieve orders")
            raise

    def get_order_by_client_id(self, client_order_id: str) -> Order:
        logging.info(
            "Retrieving order with client ID %s",
            client_order_id,
        )

        alpaca_order = self.client.get_order_by_client_id(client_order_id)

        if isinstance(alpaca_order, dict):
            alpaca_order = AlpacaOrderModel(**alpaca_order)

        return Order.from_alpaca(alpaca_order)

    def get_alpaca_order_by_client_id(self, client_order_id: str) -> AlpacaOrderModel:
        order = self.client.get_order_by_client_id(client_order_id)

        if isinstance(order, dict):
            order = AlpacaOrderModel(**order)

        return order

    def get_client_order_id(self, order: Order) -> str:
        return order.client_order_id

    def get_created_at(self, client_order_id: str) -> datetime:
        return self.get_orders(client_order_id=client_order_id)[0].created_at

    def get_updated_at(self, client_order_id: str) -> datetime:
        return self.get_orders(client_order_id=client_order_id)[0].updated_at

    def get_submitted_at(self, client_order_id: str) -> datetime | None:
        return self.get_orders(client_order_id=client_order_id)[0].submitted_at

    def get_filled_at(self, client_order_id: str) -> datetime | None:
        return self.get_orders(client_order_id=client_order_id)[0].filled_at

    def get_expired_at(self, client_order_id: str) -> datetime | None:
        return self.get_orders(client_order_id=client_order_id)[0].expired_at

    def get_expires_at(self, client_order_id: str) -> datetime | None:
        return self.get_orders(client_order_id=client_order_id)[0].expires_at

    def get_canceled_at(self, client_order_id: str) -> datetime | None:
        return self.get_orders(client_order_id=client_order_id)[0].canceled_at

    def get_failed_at(self, client_order_id: str) -> datetime | None:
        return self.get_orders(client_order_id=client_order_id)[0].failed_at

    def get_asset_id(self, client_order_id: str) -> UUID | None:
        return self.get_orders(client_order_id=client_order_id)[0].asset_id

    def get_symbol(self, client_order_id: str) -> str | None:
        return self.get_orders(client_order_id=client_order_id)[0].symbol

    def get_notional(self, client_order_id: str) -> Decimal | None:
        return self.get_orders(client_order_id=client_order_id)[0].notional

    def get_qty(self, client_order_id: str) -> Decimal | None:
        return self.get_orders(client_order_id=client_order_id)[0].qty

    def get_filled_qty(self, client_order_id: str) -> Decimal | None:
        return self.get_orders(client_order_id=client_order_id)[0].filled_qty

    def get_filled_avg_price(self, client_order_id: str) -> Decimal | None:
        return self.get_orders(client_order_id=client_order_id)[0].filled_avg_price  # noqa: E501

    def get_order_class(self, client_order_id: str) -> str | None:
        return self.get_orders(client_order_id=client_order_id)[0].order_class

    def get_order_type(self, client_order_id: str) -> str | None:
        return self.get_orders(client_order_id=client_order_id)[0].type

    def get_side(self, client_order_id: str) -> str | None:
        return self.get_orders(client_order_id=client_order_id)[0].side

    def get_time_in_force(self, client_order_id: str) -> str | None:
        return self.get_orders(client_order_id=client_order_id)[0].time_in_force  # noqa: E501

    def get_limit_price(self, client_order_id: str) -> Decimal | None:
        return self.get_orders(client_order_id=client_order_id)[0].limit_price  # noqa: E501

    def get_stop_price(self, client_order_id: str) -> Decimal | None:
        return self.get_orders(client_order_id=client_order_id)[0].stop_price  # noqa: E501

    def get_status(self, client_order_id: str) -> str | None:
        return self.get_orders(client_order_id=client_order_id)[0].status
