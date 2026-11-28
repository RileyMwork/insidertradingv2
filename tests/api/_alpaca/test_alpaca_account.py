import os
from decimal import Decimal

import pytest
from dotenv import load_dotenv

from insider_trading.api._alpaca.alpaca_account import AlpacaAccount
from insider_trading.model._alpaca.account import Account

load_dotenv()


class TestAlpacaAccount:
    alpaca: AlpacaAccount

    @pytest.fixture(autouse=True)
    def setup(self) -> None:
        api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
        api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

        if not api_key or not api_secret:
            pytest.skip("Alpaca paper API credentials are not configured.")

        self.alpaca = AlpacaAccount(
            api_key=api_key,
            api_secret=api_secret,
            paper=True,
        )

    def test_get_account(self) -> None:
        account = self.alpaca.get_account()

        assert isinstance(account, Account)
        assert account.id is not None
        assert account.account_number
        assert account.status
        assert account.currency == "USD"

        assert isinstance(account.equity, Decimal)
        assert isinstance(account.cash, Decimal)
        assert isinstance(account.buying_power, Decimal)

    def test_get_account_equity(self) -> None:
        account = self.alpaca.get_account()

        actual_equity = self.alpaca.get_account_equity()

        assert actual_equity == account.equity
        assert isinstance(actual_equity, Decimal)

    def test_get_last_account_equity(self) -> None:
        account = self.alpaca.get_account()

        actual_equity = self.alpaca.get_last_account_equity()

        assert actual_equity == account.last_equity
        assert isinstance(actual_equity, Decimal)

    def test_get_accrued_fees(self) -> None:
        account = self.alpaca.get_account()

        actual_fees = self.alpaca.get_accrued_fees()

        assert actual_fees == account.accrued_fees
        assert isinstance(actual_fees, Decimal)

    def test_get_long_market_value(self) -> None:
        account = self.alpaca.get_account()

        actual_value = self.alpaca.get_long_market_value()

        assert actual_value == account.long_market_value
        assert isinstance(actual_value, Decimal)

    def test_get_short_market_value(self) -> None:
        account = self.alpaca.get_account()

        actual_value = self.alpaca.get_short_market_value()

        assert actual_value == account.short_market_value
        assert isinstance(actual_value, Decimal)

    def test_get_position_market_value(self) -> None:
        account = self.alpaca.get_account()

        actual_value = self.alpaca.get_position_market_value()

        assert actual_value == account.position_market_value
        assert isinstance(actual_value, Decimal)

    def test_get_currency(self) -> None:
        account = self.alpaca.get_account()

        actual_currency = self.alpaca.get_currency()

        assert actual_currency == account.currency

    def test_get_cash(self) -> None:
        account = self.alpaca.get_account()

        actual_cash = self.alpaca.get_cash()

        assert actual_cash == account.cash
        assert isinstance(actual_cash, Decimal)

    def test_get_non_marginable_buying_power(self) -> None:
        account = self.alpaca.get_account()

        actual_buying_power = self.alpaca.get_non_marginable_buying_power()

        assert actual_buying_power == account.non_marginable_buying_power
        assert isinstance(actual_buying_power, Decimal)

    def test_get_shorting_enabled(self) -> None:
        account = self.alpaca.get_account()

        actual_status = self.alpaca.get_shorting_enabled()

        assert actual_status == account.shorting_enabled

    def test_get_trading_blocked(self) -> None:
        account = self.alpaca.get_account()

        actual_status = self.alpaca.get_trading_blocked()

        assert actual_status == account.trading_blocked

    def test_get_transfers_blocked(self) -> None:
        account = self.alpaca.get_account()

        actual_status = self.alpaca.get_transfers_blocked()

        assert actual_status == account.transfers_blocked

    def test_get_account_blocked(self) -> None:
        account = self.alpaca.get_account()

        actual_status = self.alpaca.get_account_blocked()

        assert actual_status == account.account_blocked

    def test_is_account_restricted(self) -> None:
        account = self.alpaca.get_account()

        expected_restriction = (
            account.shorting_enabled is False
            or account.trading_blocked is True
            or account.transfers_blocked is True
            or account.account_blocked is True
        )

        actual_restriction = self.alpaca.is_account_restricted()

        assert actual_restriction is expected_restriction
