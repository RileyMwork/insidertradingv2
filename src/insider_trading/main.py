# ----------------------------------------------------------------------------- LOGGING CONFIGURATION ----------------------------------------------------------------------------- #  # noqa: E501

# import logging

# from insider_trading.infrastructure.logging_config import configure_logging

# configure_logging()

# logger = logging.getLogger(__name__)

# ----------------------------------------------------------------------------- LOGGING CONFIGURATION ----------------------------------------------------------------------------- #  # noqa: E501


# ----------------------------------------------------------------------------- EDGAR FETCHING FILES ----------------------------------------------------------------------------- #  # noqa: E501

# from insider_trading.api.edgar.fetch_index_files import FetchIndexFiles
# from insider_trading.api.edgar.fetch_target_forms import FetchTargetForms
# from insider_trading.api.edgar.parse_index_files import ParseIndexFiles
# from insider_trading.api.edgar.parse_target_forms import ParseTargetForms


# logger.info("Starting insider trading application.")

# index_file_fetcher = FetchIndexFiles()

# index_file_content = index_file_fetcher.get_latest_index_file(max_days_back=7)

# parser = ParseIndexFiles()

# form_links = parser.extract_form_links(index_file_content, form_type="4")

# target_form_fetcher = FetchTargetForms()

# target_forms = target_form_fetcher.fetch_forms(form_links[0:5])

# target_form_parser = ParseTargetForms()

# print(target_form_parser.parse_form_four(target_forms[1], form_links[1]))

# ----------------------------------------------------------------------------- EDGAR FETCHING FILES ----------------------------------------------------------------------------- #  # noqa: E501


# ----------------------------------------------------------------------------- ALPACA TESTING ----------------------------------------------------------------------------- #  # noqa: E501

# import os

# from dotenv import load_dotenv

# from insider_trading.api._alpaca.alpaca_asset import AlpacaAsset
# from insider_trading.api._alpaca.alpaca_api_base import AlpacaApiBase

# load_dotenv()

# api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
# api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

# if not api_key or not api_secret:
#     raise ValueError("Missing Alpaca API credentials")

# alpaca_api = AlpacaApiBase(
#     api_key,
#     api_secret,
#     paper=True,
# )

# account = alpaca_api.client.get_account()

# print(account)

# alpaca_asset = AlpacaAsset(api_key, api_secret)

# asset = alpaca_asset.get_asset("AAPL")

# print(asset)

# from insider_trading.api._alpaca.alpaca_position import AlpacaPosition

# alpaca_position = AlpacaPosition(api_key, api_secret)

# alpaca_positions = alpaca_position.get_all_positions()

# # print(alpaca_positions)

# print(alpaca_position.get_position("LTCUSD"))

# from insider_trading.api._alpaca.alpaca_order import AlpacaOrder
# from alpaca.trading.enums import OrderSide, TimeInForce
# import uuid

# client_order_id = str(uuid.uuid4())

# alpaca_order = AlpacaOrder(api_key, api_secret)

# print(alpaca_order.limit_order("CURI", "2", OrderSide.BUY, TimeInForce.DAY, "5", client_order_id))
# print()
# print()
# print(alpaca_order.get_orders(client_order_id=client_order_id))

# from insider_trading.api._alpaca.alpaca_market_data import AlpacaMarketData

# data = AlpacaMarketData(api_key, api_secret)

# print(data.get_latest_stock_quote("TSLA"))

