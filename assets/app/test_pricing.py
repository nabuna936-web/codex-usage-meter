from datetime import date, timedelta
from io import BytesIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __package__:
    from . import pricing
else:
    import pricing


def request(**changes):
    fields = dict(model="gpt-6.3-astra", input=100_000, cached=80_000,
                  output=3_000, total=103_000, summary=False)
    fields.update(changes)
    return SimpleNamespace(**fields)


class UsagePricing(unittest.TestCase):
    def test_cache_hits_are_not_billed_twice(self):
        # $0.16 uncached + $0.032 cached + $0.12 output.
        self.assertAlmostEqual(pricing.usd(request()), 0.312)

    def test_long_context_uses_request_input_including_cache(self):
        short = request(input=272_000, cached=272_000, total=275_000)
        long = request(input=272_001, cached=272_000, total=275_001)
        self.assertAlmostEqual(pricing.usd(short), 0.2288)
        self.assertAlmostEqual(pricing.usd(long), 0.397616)
        long.model = "gpt-5.4-mini"
        self.assertAlmostEqual(pricing.usd(long), 0.03390075)

    def test_unknown_summary_and_corrupt_usage_are_unpriced(self):
        for fields in (dict(summary=True), dict(model="unknown"), dict(total=0),
                       dict(cached=200_000), dict(output=-5)):
            with self.subTest(fields=fields):
                self.assertIsNone(pricing.usd(request(**fields)))

    def test_custom_rates_and_dated_snapshots(self):
        entry = request(model="gpt-6.2-sol-2026-12-01")
        self.assertAlmostEqual(pricing.usd(entry), 0.078)
        self.assertAlmostEqual(pricing.usd(entry, {"gpt-6.2-sol": [1, 0, 5]}), 0.035)
        self.assertAlmostEqual(pricing.usd(request(model="custom"), {"custom": (1, 1, 1)}), 0.103)
        self.assertIsNone(pricing.usd(entry, {entry.model: (1, -1, 1)}))

    def test_quote_validation_and_timeout(self):
        today = date.today().isoformat()
        quote = dict(base="USD", amount=1, rates={"CNY": 6.81}, date=today)
        with patch.object(pricing, "urlopen", return_value=BytesIO(json.dumps(quote).encode())) as fetch:
            self.assertEqual(pricing.fetch_rate(), (6.81, today))
            fetch.assert_called_once_with(pricing.FX_URL, timeout=5)
        for fields in (dict(base="EUR"), dict(rates={"CNY": 0}),
                       dict(date=(date.today() - timedelta(days=365)).isoformat())):
            raw = json.dumps(quote | fields).encode()
            with patch.object(pricing, "urlopen", return_value=BytesIO(raw)):
                with self.assertRaises(ValueError):
                    pricing.fetch_rate()


if __name__ == "__main__":
    unittest.main()
