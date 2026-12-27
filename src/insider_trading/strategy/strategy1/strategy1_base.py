import logging
import math
from decimal import Decimal

from alpaca.trading import OrderSide, TimeInForce

from insider_trading.controller.main_controller import MainController
from insider_trading.infrastructure.logging_config import configure_logging
from insider_trading.model._alpaca.order import Order
from insider_trading.model._alpaca.quote import Quote
from insider_trading.strategy.strategy_base import StrategyBase

configure_logging()


class Strategy1Base(StrategyBase):
    def __init__(self, account: MainController) -> None:
        super().__init__()
        self.logger = logging.getLogger(__name__)
        self.account = account
        
    
    def get_latest_transaction_info(self) -> dict[str, str]:
        transactions = self.account.get_latest_insider_transactions()                 
        counts = (                                                                  
            transactions.value_counts(["issuer_trading_symbol", "transaction_code"])
            .reset_index(name="count")                                              
            .sort_values(                                                           
                by=["count", "transaction_code"],                                   
                ascending=[False, True],                                            
            )                                                                       
        )                                                                           
        top_row = counts.iloc[0]                                           
        top_symbol = top_row["issuer_trading_symbol"]                               
        top_transaction_code = top_row["transaction_code"]      
        
        self.logger.info(
                            f"Top traded symbol: {top_symbol}   |   Transaction code: {top_transaction_code}"  # noqa: E501
                        )         
        
        return {"top_symbol": top_symbol, "top_transaction_code": top_transaction_code}
    
    def get_quote(self, symbol:str) -> Quote:
        quote = self.account.get_latest_stock_quote(symbol)
        self.logger.info(
                            f"Ask Price for {symbol}: {quote.ask_price}    |    Bid Price for {symbol}: {quote.bid_price}"  # noqa: E501
                        )    
        return quote
    
    def get_latest_trade_price(self, symbol: str) -> Decimal:
        return self.account.get_latest_trade_price(symbol)
        
    
    def get_limit_price_from_quote(self, quote: Quote, transaction_code: str) -> str:
        if transaction_code == "P":
            limit_price = str(quote.ask_price)
            self.logger.info(
                                f"Limit Price for transaction code {transaction_code}: {limit_price}"  # noqa: E501
                            )    
            return limit_price
        elif transaction_code == "S":
            limit_price = str(quote.bid_price)
            self.logger.info(
                                f"Limit Price for transaction code {transaction_code}: {limit_price}"  # noqa: E501
                            )    
            return limit_price
        
        raise ValueError(f"Unsupported transaction code: {transaction_code}")
    
    def get_take_profit(
        self,
        limit_price: str,
        transaction_code: str,
        take_profit_percent: Decimal,
    ) -> str:
        take_profit = take_profit_percent / Decimal("100")
        entry_price = Decimal(limit_price)

        if transaction_code == "P":
            target_price = entry_price * (Decimal("1") + take_profit)
        elif transaction_code == "S":
            target_price = entry_price * (Decimal("1") - take_profit)
        else:
            raise ValueError(f"Unsupported transaction code: {transaction_code}")

        target_price_quantized = str(target_price.quantize(Decimal("0.01")))
        self.logger.info(
                            f"Take Profit for limit price {limit_price} and transaction code {transaction_code} with take profit percent {take_profit_percent}: {target_price_quantized}"  # noqa: E501
                        )    
        return target_price_quantized
    
    def get_stop_loss(
            self,
            limit_price: str,
            transaction_code: str,
            stop_loss_percent: Decimal,
        ) -> str:
            stop_loss = stop_loss_percent / Decimal("100")
            entry_price = Decimal(limit_price)
    
            if transaction_code == "P":
                target_price = entry_price * (Decimal("1") - stop_loss)
            elif transaction_code == "S":
                target_price = entry_price * (Decimal("1") + stop_loss)
            else:
                raise ValueError(f"Unsupported transaction code: {transaction_code}")

            target_price_quantized = str(target_price.quantize(Decimal("0.01")))    
            
            self.logger.info(
                                f"Stop Loss for limit price {limit_price} and transaction code {transaction_code} with stop loss percent {stop_loss_percent}: {target_price_quantized}"  # noqa: E501
                            )   
    
            return target_price_quantized
        
    def get_qty(
        self,
        equity_per_trade_percent: Decimal,
        quote: Quote,
        transaction_code: str,
    ) -> str:
        account = self.account.get_account_info()

        equity_percent = equity_per_trade_percent / Decimal("100")
        equity_per_trade = Decimal(str(account.equity)) * equity_percent

        if transaction_code == "P":
            price = Decimal(str(quote.ask_price))
        elif transaction_code == "S":
            price = Decimal(str(quote.bid_price))
        else:
            raise ValueError(f"Unsupported transaction code: {transaction_code}")

        if price <= 0:
            raise ValueError("Quote price must be greater than zero.")

        if not Decimal("0") < equity_per_trade_percent <= Decimal("100"):
            raise ValueError("Equity percentage must be between 0 and 100.")

        qty = str(math.floor(equity_per_trade / price))
        self.logger.info(
                            f"Qty for equity {account.equity} and transaction code {transaction_code} with equity per trade percent: {equity_per_trade}"  # noqa: E501
                        ) 
        return qty
    
    def get_qty_from_latest_trade_price(
            self,
            equity_per_trade_percent: Decimal,
            latest_trade_price: Decimal,
            transaction_code: str,
        ) -> str:
            account = self.account.get_account_info()
    
            equity_percent = equity_per_trade_percent / Decimal("100")
            equity_per_trade = Decimal(str(account.equity)) * equity_percent
    
            if latest_trade_price <= 0:
                raise ValueError("Quote price must be greater than zero.")
    
            if not Decimal("0") < equity_per_trade_percent <= Decimal("100"):
                raise ValueError("Equity percentage must be between 0 and 100.")
    
            qty = str(math.floor(equity_per_trade / Decimal(latest_trade_price)))
            self.logger.info(
                                f"Qty for equity {account.equity} and transaction code {transaction_code} with equity per trade percent: {equity_per_trade}"  # noqa: E501
                            ) 
            return qty
    
    def get_side(self, transaction_code: str) -> OrderSide:
        if transaction_code == "P":
            return OrderSide.BUY
        if transaction_code == "S":
            return OrderSide.SELL
        
        raise ValueError("Equity percentage must be between 0 and 100.")
        

        
        
    def place_bracket_order(self) -> Order:
        transaction_info = self.get_latest_transaction_info()
        symbol = transaction_info["top_symbol"]
        transaction_code = transaction_info["top_transaction_code"]
        
        side = self.get_side(transaction_code)
        
        quote = self.get_quote(symbol)
        
        qty = self.get_qty(Decimal("50"), quote, transaction_code)
        
        limit_price = self.get_limit_price_from_quote(quote, transaction_code)
        take_profit = self.get_take_profit(limit_price, transaction_code, Decimal("2"))
        stop_loss = self.get_stop_loss(limit_price, transaction_code, Decimal("0.75"))
        
        unique_id = self.account.get_unique_id() + "_bracket"
            
        order = self.account.place_bracket_order(symbol, qty, side, TimeInForce.DAY, limit_price, take_profit, stop_loss, unique_id)  # noqa: E501
        
        return order
    
    def place_market_order(self) -> Order:
        transaction_info = self.get_latest_transaction_info()
        symbol = transaction_info["top_symbol"]
        transaction_code = transaction_info["top_transaction_code"]
        
        side = self.get_side(transaction_code)
        
        latest_trade_price = self.get_latest_trade_price(symbol)
        qty = self.get_qty_from_latest_trade_price(Decimal("50"), latest_trade_price, transaction_code)  # noqa: E501
        unique_id = self.account.get_unique_id() + "_market"
        order = self.account.place_market_order(symbol, qty, side, TimeInForce.DAY, unique_id)
        return order
    
    def place_oco_order(self, entry_order: Order) -> Order:
        symbol = entry_order.symbol
        
        if entry_order.side == "buy":
            transaction_code = "S"
        elif entry_order.side == "sell":
            transaction_code = "P"
        else:
            raise ValueError("Incorrect or non existent entry order side")
        
        side = self.get_side(transaction_code)
        
        take_profit_price = self.get_take_profit(str(entry_order.filled_avg_price), transaction_code, Decimal("2"))  # noqa: E501
        stop_loss_price = self.get_stop_loss(str(entry_order.filled_avg_price), transaction_code, Decimal("0.75"))  # noqa: E501
        qty = entry_order.filled_qty
        unique_id = self.account.get_unique_id() + "_oco"
        order = self.account.place_oco_order(symbol if symbol else "", str(qty), side, TimeInForce.DAY, take_profit_price, stop_loss_price, unique_id)  # noqa: E501
        return order
        
        
    def execute_strategy_1(self) -> bool:
        market_entry_order = self.place_market_order()

        is_market_order_filled = self.account.monitor_order_until_filled(market_entry_order)

        if is_market_order_filled:
            oco_order = self.place_oco_order(market_entry_order)
            oco_order_filled = self.account.monitor_oco_order_until_filled(oco_order)
            return oco_order_filled
        return False
        
# strategy_base = StrategyBase()        
# strategy_1_base = Strategy1Base(strategy_base.account_1)

# market_entry_order = strategy_1_base.place_market_order()

# is_market_order_filled = strategy_1_base.account.monitor_order_until_filled(market_entry_order)

# if is_market_order_filled:
#     oco_order = strategy_1_base.place_oco_order(market_entry_order)
#     oco_order_filled = strategy_1_base.account.monitor_oco_order_until_filled(oco_order)

