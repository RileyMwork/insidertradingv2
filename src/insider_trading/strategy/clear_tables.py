import logging

from insider_trading.strategy.strategy_base import StrategyBase


class ClearTables(StrategyBase):
    def __init__(self) -> None:
        self.logger = logging.getLogger(__name__)
        
    
    def clear_pending_orders(self) -> None:
        self.account_1.delete_pending_orders()
    
    def sell_all_and_clear_active_positions(self) -> None:
        self.account_1.delete_active_positions()