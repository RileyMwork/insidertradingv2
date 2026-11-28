import logging

from alpaca.trading.models import Asset as AlpacaAssetModel

from insider_trading.api._alpaca.alpaca_api_base import AlpacaApiBase
from insider_trading.model._alpaca.asset import Asset


class AlpacaAsset(AlpacaApiBase):
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        paper: bool = True,
    ) -> None:
        super().__init__(api_key, api_secret, paper)
        self.logger = logging.getLogger(__name__)

    def get_asset(self, symbol: str) -> Asset:
        self.logger.info("Fetching asset information for %s.", symbol)

        response = self.client.get_asset(symbol)

        if not isinstance(response, AlpacaAssetModel):
            raise TypeError("Expected Alpaca Asset response")

        return Asset.from_alpaca(response)

    def get_asset_exchange(self, asset: str) -> str:
        return self.get_asset(asset).exchange

    def get_asset_name(self, asset: str) -> str | None:
        return self.get_asset(asset).name

    def get_asset_status(self, asset: str) -> str | None:
        return self.get_asset(asset).status

    def get_asset_tradable(self, asset: str) -> bool:
        return self.get_asset(asset).tradable

    def get_asset_shortable(self, asset: str) -> bool:
        return self.get_asset(asset).shortable

    def get_asset_fractionable(self, asset: str) -> bool:
        return self.get_asset(asset).fractionable

    def is_asset_restricted(self, symbol: str) -> bool:
        asset = self.get_asset(symbol)

        if not asset.tradable:
            self.logger.warning("Asset is not tradable")
            return True

        if not asset.shortable:
            self.logger.warning("Asset is not shortable")
            return True

        if asset.status != "active":
            self.logger.warning("Asset is not active")
            return True

        return False
