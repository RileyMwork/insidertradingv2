import logging
import os

from dotenv import load_dotenv

from insider_trading.controller.main_controller import MainController
from insider_trading.infrastructure.logging_config import configure_logging

configure_logging()

logger = logging.getLogger(__name__)

load_dotenv()

api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

if not api_key or not api_secret:
    raise ValueError("Missing Alpaca API credentials")

controller = MainController(api_key, api_secret)

controller.delete_pending_orders()
controller.delete_active_positions()
controller.update_account_history()
