

from insider_trading.strategy.strategy1.strategy1_base import Strategy1Base
from insider_trading.strategy.strategy_base import StrategyBase


class StrategyController(StrategyBase):
    def __init__(self) -> None:
        super().__init__()
        self.strategy_1 = Strategy1Base(self.account_1)
        
    def execute_strategy_1(self) -> bool:
        return self.strategy_1.execute_strategy_1()