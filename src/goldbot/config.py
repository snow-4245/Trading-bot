from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    symbol: str = "GLD"
    capital_usd: float = 100.0
    risk_fraction: float = 0.01
    paper_only: bool = True
    api_key: str | None = None
    secret_key: str | None = None
    base_url: str = "https://paper-api.alpaca.markets"
    data_feed: str = "iex"

    @classmethod
    def from_env(cls) -> "Settings":
        settings = cls(
            symbol=os.getenv("BOT_SYMBOL", "GLD").upper(),
            capital_usd=float(os.getenv("BOT_CAPITAL_USD", "100")),
            risk_fraction=float(os.getenv("BOT_RISK_FRACTION", "0.01")),
            paper_only=os.getenv("BOT_PAPER_ONLY", "true").lower() == "true",
            api_key=os.getenv("ALPACA_API_KEY"),
            secret_key=os.getenv("ALPACA_SECRET_KEY"),
            base_url=os.getenv("APCA_API_BASE_URL", "https://paper-api.alpaca.markets"),
            data_feed=os.getenv("ALPACA_DATA_FEED", "iex").lower(),
        )
        if settings.capital_usd <= 0:
            raise ValueError("BOT_CAPITAL_USD must be positive")
        if not 0 < settings.risk_fraction <= 0.01:
            raise ValueError("Risk fraction must be greater than 0 and no more than 1%")
        if not settings.paper_only:
            raise ValueError("This starter is paper-only; BOT_PAPER_ONLY must remain true")
        if "paper-api.alpaca.markets" not in settings.base_url:
            raise ValueError("Refusing non-paper Alpaca endpoint")
        return settings

    @property
    def risk_budget_usd(self) -> float:
        return self.capital_usd * self.risk_fraction
