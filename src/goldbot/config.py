from dataclasses import dataclass
from urllib.parse import urlparse
import os


@dataclass(frozen=True)
class Settings:
    symbol: str = "GLDM"
    capital_gbp: float = 1000.0
    risk_fraction: float = 0.01
    paper_only: bool = True
    execute_paper: bool = False
    api_key: str | None = None
    secret_key: str | None = None
    base_url: str = "https://paper-api.alpaca.markets"
    data_feed: str = "iex"

    @classmethod
    def from_env(cls) -> "Settings":
        settings = cls(
            symbol=os.getenv("BOT_SYMBOL", "GLDM").upper(),
            capital_gbp=float(os.getenv("BOT_CAPITAL_GBP", "1000")),
            risk_fraction=float(os.getenv("BOT_RISK_FRACTION", "0.01")),
            paper_only=os.getenv("BOT_PAPER_ONLY", "true").lower() == "true",
            execute_paper=os.getenv("BOT_EXECUTE_PAPER", "false").lower() == "true",
            api_key=os.getenv("ALPACA_API_KEY"),
            secret_key=os.getenv("ALPACA_SECRET_KEY"),
            base_url=os.getenv("APCA_API_BASE_URL", "https://paper-api.alpaca.markets"),
            data_feed=os.getenv("ALPACA_DATA_FEED", "iex").lower(),
        )
        if settings.symbol != "GLDM":
            raise ValueError("This configured strategy is restricted to GLDM")
        if settings.capital_gbp <= 0:
            raise ValueError("BOT_CAPITAL_GBP must be positive")
        if not 0 < settings.risk_fraction <= 0.01:
            raise ValueError("Risk fraction must be >0 and <=1%")
        if not settings.paper_only:
            raise ValueError("This starter is paper-only")
        parsed = urlparse(settings.base_url)
        if parsed.scheme != "https" or parsed.hostname != "paper-api.alpaca.markets":
            raise ValueError("Refusing any endpoint other than https://paper-api.alpaca.markets")
        return settings
