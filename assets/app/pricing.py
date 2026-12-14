"""Estimate API-equivalent token costs. No session data goes to the FX service."""

from datetime import date, timedelta
import json
from math import isfinite
import re
from urllib.request import urlopen


PRICE_URL = "https://developers.openai.com/api/docs/pricing/"
PRICE_DATE = "2026-12-15"
FX_URL = "https://api.frankfurter.dev/v1/latest?base=USD&symbols=CNY"
DEFAULT_FX = 6.692
FX_DATE = "2026-12-14"

# Standard USD per million tokens: uncached input, cached input, output.
RATES: dict[str, tuple[float, float, float]] = {
    "gpt-6.3-astra": (8, 0.4, 40),
    "gpt-6.2-astra": (8, 0.4, 40),
    "gpt-6.2-sol": (2, 0.1, 10),
    "gpt-6.1-sol": (2, 0.1, 10),
    "gpt-6.1-terra": (1, 0.05, 5),
    "gpt-6-astra": (10, 1, 50),
    "gpt-6-sol": (2, 0.2, 10),
    "gpt-6-luna": (0.1, 0.01, 0.5),
    "gpt-5.6-sol": (5, 0.5, 30),
    "gpt-5.6-terra": (2, 0.2, 12),
    "gpt-5.6-luna": (0.2, 0.02, 1.2),
    "gpt-5.5": (5, 0.5, 30),
    "gpt-5.4": (2.5, 0.25, 15),
    "gpt-5.4-mini": (0.75, 0.075, 4.5),
    "gpt-5.4-nano": (0.2, 0.02, 1.25),
    "gpt-5.3-codex": (1.75, 0.175, 14),
    "gpt-5.2": (1.75, 0.175, 14),
    "gpt-5.1": (1.25, 0.125, 10),
    "gpt-4.1": (2, 0.5, 8),
    "gpt-4.1-mini": (0.4, 0.1, 1.6),
    "gpt-4o": (2.5, 1.25, 10),
    "gpt-4o-mini": (0.15, 0.075, 0.6),
}
_LONG_CONTEXT = {
    model for model in RATES
    if model.startswith(("gpt-6", "gpt-5.6-")) or model in ("gpt-5.5", "gpt-5.4")
}


def usd(entry, overrides=None) -> float | None:
    """Price one request, keeping incomplete records out of the money total."""
    if entry.summary or not entry.model:
        return None
    model = entry.model.strip().lower()
    base = re.sub(r"-\d{4}-\d{2}-\d{2}$", "", model)
    custom = overrides or {}
    rates = custom.get(model, custom.get(base, RATES.get(base)))
    if not isinstance(rates, (list, tuple)) or len(rates) != 3:
        return None
    if not all(type(p) in (float, int) and isfinite(p) and p >= 0 for p in rates):
        return None
    incoming, cached, output = entry.input, entry.cached, entry.output
    if not all(type(n) is int and n >= 0 for n in (incoming, cached, output, entry.total)):
        return None
    if cached > incoming or incoming + output != entry.total:
        return None

    # Cache hits are a subset of input. Reasoning is already included in output.
    normal_price, cached_price, output_price = rates
    input_cost = (incoming - cached) * normal_price + cached * cached_price
    output_cost = output * output_price
    if incoming > 272_000 and base in _LONG_CONTEXT:
        input_cost *= 2
        output_cost *= 1.5
    return (input_cost + output_cost) / 1_000_000


def fetch_rate() -> tuple[float, str]:
    """Return CNY per USD and the quote date. The caller retains its last good rate on error."""
    with urlopen(FX_URL, timeout=5) as response:
        data = json.loads(response.read(8192))
    if data["base"] != "USD" or data["amount"] != 1:
        raise ValueError("Unexpected FX base or amount")
    rate = data["rates"]["CNY"]
    if type(rate) not in (float, int) or not 1 < rate < 20:
        raise ValueError("Invalid USD/CNY quote")
    quoted = date.fromisoformat(data["date"])
    if not date.today() - timedelta(days=21) <= quoted <= date.today() + timedelta(days=1):
        raise ValueError("Stale or future FX quote")
    return float(rate), quoted.isoformat()
