import logging
import os

from dotenv import load_dotenv

from insider_trading.controller.main_controller import MainController

load_dotenv()

class StrategyBase:
    def __init__(self) -> None:
        self.logger = logging.getLogger(__name__)
        
        api_key_1 = os.getenv("TEST_ACCOUNT_1_API_KEY")         
        api_secret_1 = os.getenv("TEST_ACCOUNT_1_API_SECRET")   
        if not api_key_1 or not api_secret_1:                     
            raise ValueError("Missing Alpaca API credentials")
        self.account_1 = MainController(api_key_1, api_secret_1, True)

# controller.delete_pending_orders()
# controller.delete_active_positions()
# controller.update_account_history()
