# from decimal import Decimal
# import logging
# import os

# # from alpaca.trading import OrderSide, TimeInForce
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

# files = controller.get_latest_insider_transactions()
# print(files)

# from alpaca.data.requests import StockLatestTradeRequest

# request = StockLatestTradeRequest(
#     symbol_or_symbols="PANW",
# )

# trades = controller.alpaca_service.alpaca_market_data.client.get_stock_latest_trade(request)
# latest_trade = trades["PANW"]

# current_price = Decimal(str(latest_trade.price))  # noqa: F821
# print(current_price)

# unique_id = controller.get_unique_id()

# entry_order = controller.place_limit_order(
#     "CURI", "1", OrderSide.BUY, TimeInForce.DAY, "2.65", unique_id
# )  # noqa: E501

# entry_order_filled = controller.monitor_order_until_filled(entry_order)

# if entry_order_filled:
#     exit_order = controller.place_limit_order(
#         "CURI", "1", OrderSide.SELL, TimeInForce.DAY, "2.05", unique_id, False
#     )  # noqa: E501
#     exit_order_filled = controller.monitor_order_until_filled(exit_order)
#     if exit_order_filled:
#         controller.delete_pending_orders()
#         controller.monitor_active_positions()
