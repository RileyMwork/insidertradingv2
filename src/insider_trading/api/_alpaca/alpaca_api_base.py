from alpaca.trading.client import TradingClient

from insider_trading.api.base_http_client import BaseHttpClient
from insider_trading.api.rate_limiter import RateLimiter


class AlpacaApiBase(BaseHttpClient):
    def __init__(
        self,
        api_key: str,
        secret_key: str,
        paper: bool = True,
    ) -> None:
        super().__init__(
            rate_limiter=RateLimiter(1),
            status_forcelist=[429, 500, 502, 503, 504],
        )

        self.paper = paper

        self.base_url = (
            "https://paper-api.alpaca.markets/v2/" if paper else "https://api.alpaca.markets/v2/"
        )

        self.client = TradingClient(
            api_key=api_key,
            secret_key=secret_key,
            paper=paper,
        )
