import logging

from insider_trading.controller.main_controller import MainController
from insider_trading.strategy.strategy_base import StrategyBase


class UpdateTables(StrategyBase):
    def __init__(self, account: MainController) -> None:
        self.logger = logging.getLogger(__name__)
        self.account = account
        
    
    def update_account_table(self) -> None:
        self.account.update_account_history()