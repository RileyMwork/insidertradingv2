import os

import pytest
from dotenv import load_dotenv

from insider_trading.api._alpaca.alpaca_asset import AlpacaAsset
from insider_trading.model._alpaca.asset import Asset

load_dotenv()


class TestAlpacaAsset:
    alpaca: AlpacaAsset
    symbol: str = "AAPL"

    @pytest.fixture(autouse=True)
    def setup(self) -> None:
        api_key = os.getenv("TEST_ACCOUNT_1_API_KEY")
        api_secret = os.getenv("TEST_ACCOUNT_1_API_SECRET")

        if not api_key or not api_secret:
            pytest.skip("Alpaca paper API credentials are not configured.")

        self.alpaca = AlpacaAsset(
            api_key=api_key,
            api_secret=api_secret,
            paper=True,
        )

    def test_get_asset(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)

        assert isinstance(asset, Asset)
        assert asset.symbol == self.symbol
        assert asset.name
        assert asset.asset_class == "us_equity"
        assert asset.exchange
        assert asset.status == "active"

    def test_get_asset_exchange(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)
        actual_exchange = self.alpaca.get_asset_exchange(self.symbol)

        assert actual_exchange == asset.exchange
        assert isinstance(actual_exchange, str)

    def test_get_asset_name(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)
        actual_name = self.alpaca.get_asset_name(self.symbol)

        assert actual_name == asset.name
        assert isinstance(actual_name, str)

    def test_get_asset_status(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)
        actual_status = self.alpaca.get_asset_status(self.symbol)

        assert actual_status == asset.status
        assert isinstance(actual_status, str)

    def test_get_asset_tradable(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)
        actual_tradable = self.alpaca.get_asset_tradable(self.symbol)

        assert actual_tradable == asset.tradable
        assert isinstance(actual_tradable, bool)

    def test_get_asset_shortable(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)
        actual_shortable = self.alpaca.get_asset_shortable(self.symbol)

        assert actual_shortable == asset.shortable
        assert isinstance(actual_shortable, bool)

    def test_get_asset_fractionable(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)
        actual_fractionable = self.alpaca.get_asset_fractionable(self.symbol)

        assert actual_fractionable == asset.fractionable
        assert isinstance(actual_fractionable, bool)

    def test_is_asset_restricted(self) -> None:
        asset = self.alpaca.get_asset(self.symbol)

        expected_restriction = (
            asset.tradable is False or asset.shortable is False or asset.status != "active"
        )

        actual_restriction = self.alpaca.is_asset_restricted(self.symbol)

        assert actual_restriction is expected_restriction
