from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import GetAssetsRequest
from alpaca.trading.enums import AssetClass, AssetStatus


def clients(settings):
    parsed = urlparse(settings.base_url)
    if (not settings.paper_only or parsed.scheme != "https"
            or parsed.hostname != "paper-api.alpaca.markets"):
        raise RuntimeError("Paper-only safety check failed")
    if not settings.api_key or not settings.secret_key:
        raise RuntimeError("Set ALPACA_API_KEY and ALPACA_SECRET_KEY in your local environment")
    trading = TradingClient(settings.api_key, settings.secret_key, paper=True)
    # The execution module requires this marker, set only on this paper=True client.
    trading._goldbot_paper_verified = True
    data = StockHistoricalDataClient(settings.api_key, settings.secret_key)
    return trading, data


def verify_asset(trading, symbol: str):
    assets = trading.get_all_assets(GetAssetsRequest(
        status=AssetStatus.ACTIVE, asset_class=AssetClass.US_EQUITY
    ))
    asset = next((a for a in assets if a.symbol == symbol), None)
    if asset is None or not asset.tradable:
        raise RuntimeError(f"{symbol} is not currently active and tradable on this Alpaca account")
    return asset


def recent_bars(data, symbol: str, days: int = 30, feed: str = "iex"):
    """Fetch 15-minute bars and exclude the still-forming current interval."""
    end = datetime.now(timezone.utc)
    request = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame(15, TimeFrameUnit.Minute),
        start=end - timedelta(days=days),
        end=end,
        feed=feed,
    )
    frame = data.get_stock_bars(request).df
    if frame.empty:
        raise RuntimeError(f"No recent bars returned for {symbol}; check data permissions/feed")
    if "symbol" in frame.index.names:
        frame = frame.xs(symbol, level="symbol")
    frame = frame[["open", "high", "low", "close", "volume"]].dropna().sort_index()

    # Alpaca timestamps identify the start of each 15-minute candle. Do not
    # let a partially formed candle generate an entry signal.
    current_bar_start = end.replace(
        minute=(end.minute // 15) * 15, second=0, microsecond=0
    )
    frame = frame.loc[frame.index < current_bar_start]
    if frame.empty:
        raise RuntimeError(f"No completed 15-minute bars returned for {symbol}")
    return frame
