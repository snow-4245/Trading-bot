from dataclasses import dataclass
from datetime import date
import requests

@dataclass(frozen=True)
class FxQuote:
    rate: float
    quote_date: str

def get_gbp_usd_rate() -> FxQuote:
    # Latest published ECB reference rate via Frankfurter; not a live executable quote.
    response = requests.get('https://api.frankfurter.app/latest', params={'from': 'GBP', 'to': 'USD'}, timeout=8)
    response.raise_for_status()
    payload = response.json()
    rate = float(payload['rates']['USD'])
    quote_date = str(payload['date'])
    if rate <= 0 or date.fromisoformat(quote_date) > date.today():
        raise ValueError('FX service returned an invalid or future-dated rate')
    return FxQuote(rate=rate, quote_date=quote_date)

def gbp_to_usd(amount_gbp: float, quote: FxQuote) -> float:
    if amount_gbp <= 0 or quote.rate <= 0: raise ValueError('Amount and FX rate must be positive')
    return round(amount_gbp * quote.rate, 2)
