import pytest
from goldbot.currency import FxQuote, gbp_to_usd


def test_one_hundred_pounds_converts_to_usd():
    assert gbp_to_usd(100, FxQuote(rate=1.2763, quote_date='2026-12-16')) == 127.63


def test_reject_non_positive_amount_or_rate():
    with pytest.raises(ValueError):
        gbp_to_usd(0, FxQuote(rate=1.27, quote_date='2026-12-16'))
    with pytest.raises(ValueError):
        gbp_to_usd(100, FxQuote(rate=0, quote_date='2026-12-16'))
