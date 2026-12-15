# import logging
# import math
# import os
# import time
# from decimal import Decimal

# from alpaca.trading import OrderSide, TimeInForce
# from alpaca.trading.enums import PositionSide
# from dotenv import load_dotenv

# from insider_trading.controller.main_controller import MainController
# from insider_trading.infrastructure.logging_config import configure_logging

# configure_logging()

# logger = logging.getLogger(__name__)

# load_dotenv()

# api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
# api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

# if not api_key or not api_secret:
#     raise ValueError("Missing Alpaca API credentials")

# controller = MainController(api_key, api_secret)

# transactions = controller.get_latest_insider_transactions()
# counts = (
#     transactions.value_counts(["issuer_trading_symbol", "transaction_code"])
#     .reset_index(name="count")
#     .sort_values(
#         by=["count", "transaction_code"],
#         ascending=[False, True],
#     )
# )

# top_row = counts.iloc[0]

# top_symbol = top_row["issuer_trading_symbol"]
# top_transaction_code = top_row["transaction_code"]

# quote = controller.get_latest_stock_quote(top_symbol)

# midpoint = (quote.bid_price + quote.ask_price) / 2

# unique_id = controller.get_unique_id()

# order_side = OrderSide.BUY if top_transaction_code == "P" else OrderSide.SELL  # noqa: E501

# account_info = controller.get_account_info()

# equity = account_info.equity

# equity_trade_percent = 0.5

# qty = math.floor(float(equity) * equity_trade_percent / float(midpoint))

# if midpoint <= 0:
#     raise ValueError("Invalid midpoint quote.")

# if qty <= 0:
#     raise ValueError("Calculated order quantity is zero.")

# entry_order = controller.place_limit_order(
#     top_symbol, str(qty), order_side, TimeInForce.DAY, str(midpoint), unique_id
# )  # noqa: E501

# entry_order_filled = controller.monitor_order_until_filled(entry_order)

# if entry_order_filled:
#     fill_price = entry_order.filled_avg_price
#     if fill_price is None:
#         raise ValueError("Entry order has no average fill price.")

#     exit_order_side = OrderSide.BUY if order_side == OrderSide.SELL else OrderSide.SELL
#     profit_target = Decimal("0.02")

#     if order_side == OrderSide.BUY:
#         exit_limit = fill_price * (Decimal("1") + profit_target)
#     else:
#         exit_limit = fill_price * (Decimal("1") - profit_target)
#     exit_order = controller.place_limit_order(
#         top_symbol, str(qty), exit_order_side, TimeInForce.DAY, str(exit_limit), unique_id, False
#     )  # noqa: E501


# poll_interval = 30
# stop_loss_percent = Decimal("0.01")

# while True:
#     position = controller.get_position(top_symbol)

#     if position is None:
#         logger.info("Position closed for %s.", top_symbol)
#         break

#     entry_price = Decimal(str(position.avg_entry_price))
#     current_price = Decimal(str(position.current_price))

#     if position.side == PositionSide.LONG:
#         stop_price = entry_price * (Decimal("1") - stop_loss_percent)
#         stop_triggered = current_price <= stop_price

#     else:
#         stop_price = entry_price * (Decimal("1") + stop_loss_percent)
#         stop_triggered = current_price >= stop_price

#     logger.info(
#         "%s | Side: %s | Entry: %s | Current: %s | Stop: %s",
#         top_symbol,
#         position.side,
#         entry_price,
#         current_price,
#         stop_price,
#     )

#     if stop_triggered:
#         logger.warning(
#             "Stop loss triggered for %s. Closing position.",
#             top_symbol,
#         )

#         controller.alpaca_service.alpaca_order.client.close_position(top_symbol)
#         break

#     time.sleep(poll_interval)


