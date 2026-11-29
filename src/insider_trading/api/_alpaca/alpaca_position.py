import logging
from decimal import Decimal

from alpaca.trading.models import Position as AlpacaPositionModel

from insider_trading.api._alpaca.alpaca_api_base import AlpacaApiBase
from insider_trading.model._alpaca.position import Position


class AlpacaPosition(AlpacaApiBase):
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        paper: bool = True,
    ) -> None:
        super().__init__(api_key, api_secret, paper)
        self.logger = logging.getLogger(__name__)

    def get_all_positions(self) -> list[Position]:
        self.logger.info("Retrieving all open positions")

        try:
            positions = self.client.get_all_positions()

            if not isinstance(positions, list):
                self.logger.error(
                    "Unexpected response retrieving positions: %s",
                    positions,
                )
                raise TypeError("Expected a list of Alpaca Position objects")

            converted_positions = [Position.from_alpaca(position) for position in positions]

            self.logger.info(
                "Successfully retrieved %d open positions",
                len(converted_positions),
            )

            return converted_positions

        except Exception:
            self.logger.exception("Failed to retrieve all open positions")
            raise

    def get_position(self, ticker: str) -> Position:
        self.logger.info("Retrieving position for %s", ticker)

        try:
            position = self.client.get_open_position(ticker)

            if not isinstance(position, AlpacaPositionModel):
                self.logger.error(
                    "Unexpected response retrieving position for %s: %s",
                    ticker,
                    position,
                )
                raise TypeError("Expected an Alpaca Position object")

            converted_position = Position.from_alpaca(position)

            self.logger.info(
                "Successfully retrieved position for %s",
                ticker,
            )

            return converted_position

        except Exception:
            self.logger.exception(
                "Failed to retrieve position for %s",
                ticker,
            )
            raise

    def get_avg_entry_price(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving average entry price for %s", ticker)
        return self.get_position(ticker).avg_entry_price

    def get_change_today(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving daily price change for %s", ticker)
        return self.get_position(ticker).change_today

    def get_cost_basis(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving cost basis for %s", ticker)
        return self.get_position(ticker).cost_basis

    def get_current_price(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving current price for %s", ticker)
        return self.get_position(ticker).current_price

    def get_lastday_price(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving last day price for %s", ticker)
        return self.get_position(ticker).lastday_price

    def get_market_value(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving market value for %s", ticker)
        return self.get_position(ticker).market_value

    def get_qty(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving quantity for %s", ticker)
        return self.get_position(ticker).qty

    def get_qty_available(self, ticker: str) -> Decimal:
        self.logger.debug("Retrieving available quantity for %s", ticker)
        return self.get_position(ticker).qty_available

    def get_side(self, ticker: str) -> str:
        self.logger.debug("Retrieving position side for %s", ticker)
        return self.get_position(ticker).side

    def get_symbol(self, ticker: str) -> str:
        self.logger.debug("Retrieving position symbol for %s", ticker)
        return self.get_position(ticker).symbol
