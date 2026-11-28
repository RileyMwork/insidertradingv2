import logging
from decimal import Decimal

from alpaca.trading.models import TradeAccount

from insider_trading.api._alpaca.alpaca_api_base import AlpacaApiBase
from insider_trading.model._alpaca.account import Account


class AlpacaAccount(AlpacaApiBase):
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        paper: bool = True,
    ) -> None:
        super().__init__(api_key, api_secret, paper)
        self.logger = logging.getLogger(__name__)

    def get_account(self) -> Account:
        try:
            response = self.client.get_account()

            if not isinstance(response, TradeAccount):
                raise TypeError("Expected Alpaca TradeAccount response")

            self.logger.info("Successfully fetched Alpaca account information.")
            return Account.from_alpaca(response)

        except Exception:
            self.logger.exception("Error fetching Alpaca account")
            raise

    def get_account_equity(self) -> Decimal:
        self.logger.info("Fetching account equity from Alpaca.")
        return self.get_account().equity

    def get_last_account_equity(self) -> Decimal:
        self.logger.info("Fetching last account equity from Alpaca.")
        return self.get_account().last_equity

    def get_accrued_fees(self) -> Decimal:
        self.logger.info("Fetching accrued fees from Alpaca.")
        return self.get_account().accrued_fees

    def get_long_market_value(self) -> Decimal:
        self.logger.info("Fetching long market value from Alpaca.")
        return self.get_account().long_market_value

    def get_short_market_value(self) -> Decimal:
        self.logger.info("Fetching short market value from Alpaca.")
        return self.get_account().short_market_value

    def get_position_market_value(self) -> Decimal:
        self.logger.info("Fetching position market value from Alpaca.")
        return self.get_account().position_market_value

    def get_currency(self) -> str | None:
        self.logger.info("Fetching account currency from Alpaca.")
        return self.get_account().currency

    def get_cash(self) -> Decimal:
        self.logger.info("Fetching account cash from Alpaca.")
        return self.get_account().cash

    def get_non_marginable_buying_power(self) -> Decimal:
        self.logger.info("Fetching non-marginable buying power from Alpaca.")
        return self.get_account().non_marginable_buying_power

    def get_shorting_enabled(self) -> bool | None:
        self.logger.info("Fetching shorting enabled status from Alpaca.")
        return self.get_account().shorting_enabled

    def get_trading_blocked(self) -> bool | None:
        self.logger.info("Fetching trading blocked status from Alpaca.")
        return self.get_account().trading_blocked

    def get_transfers_blocked(self) -> bool | None:
        self.logger.info("Fetching transfers blocked status from Alpaca.")
        return self.get_account().transfers_blocked

    def get_account_blocked(self) -> bool | None:
        self.logger.info("Fetching account blocked status from Alpaca.")
        return self.get_account().account_blocked

    def is_account_restricted(self) -> bool:
        self.logger.info("Checking if account is restricted.")

        account = self.get_account()

        restrictions = {
            "Shorting is disabled": account.shorting_enabled is False,
            "Trading is blocked": account.trading_blocked is True,
            "Transfers are blocked": account.transfers_blocked is True,
            "Account is blocked": account.account_blocked is True,
        }

        active_restrictions = [
            restriction for restriction, is_restricted in restrictions.items() if is_restricted
        ]

        if active_restrictions:
            for restriction in active_restrictions:
                self.logger.warning("Account is restricted: %s.", restriction)

            return True

        self.logger.info("Account is not restricted.")
        return False
