import logging

from insider_trading.controller.main_controller import MainController
from insider_trading.strategy.strategy_base import StrategyBase


class ClearTables(StrategyBase):
    def __init__(self, account: MainController) -> None:
        self.logger = logging.getLogger(__name__)
        self.account = account
        
    
    def clear_pending_orders(self) -> None:
        self.account.delete_pending_orders()
    
    def sell_all_and_clear_active_positions(self) -> None:
        self.account.delete_active_positions()