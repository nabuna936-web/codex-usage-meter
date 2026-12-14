"""Local, read-only usage report. Does not query account balances."""
import argparse
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "assets" / "app"))
import pricing
from usage import Collector


def main():
    p = argparse.ArgumentParser(description="Read local Codex usage, not account balance.")
    p.add_argument("--codex-home", type=Path)
    p.add_argument("--fx", type=float, default=pricing.DEFAULT_FX)
    p.add_argument("--details", action="store_true", help="Include private chat titles in terminal only.")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if not math.isfinite(args.fx) or args.fx <= 0:
        p.error("--fx must be a finite positive number")
    collector = Collector(args.codex_home)
    entries = collector.scan()
    today = datetime.now(timezone(timedelta(hours=8))).date()
    spans = {}
    for name in ("today", "month", "total"):
        rows = [e for e in entries if name == "total" or not e.summary and
                (e.ts.date() == today if name == "today" else
                 (e.ts.year, e.ts.month) == (today.year, today.month))]
        priced = [(e, pricing.usd(e)) for e in rows]
        spans[name] = {
            "tokens": sum(e.total for e in rows),
            "unpriced_tokens": sum(e.total for e, amount in priced if amount is None),
            "estimated_cny": round(sum(amount for _, amount in priced if amount is not None) * args.fx, 4)
                             if any(amount is not None for _, amount in priced) or not rows else None,
        }
    output = {"date": today.isoformat(), "timezone": "Asia/Shanghai",
              "usd_cny": args.fx, "price_snapshot": pricing.PRICE_DATE,
              "kind": "API-equivalent estimate; account balance unavailable",
              "usage": spans, "warnings": collector.errors}
    if args.details:
        output["sessions"] = []
        groups = defaultdict(list)
        for e in entries:
            groups[e.sid].append(e)
        for sid, rows in groups.items():
            output["sessions"].append({"id": sid, "title": rows[-1].title,
                                       "tokens": sum(e.total for e in rows)})
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        print(f"Codex local usage / {today} / USD-CNY {args.fx}")
        for name, stats in spans.items():
            amount = stats["estimated_cny"]
            money = "unavailable" if amount is None else f"CNY {amount:.2f}"
            print(f"{name:>5}  {stats['tokens']:>14,} tokens  {money}  "
                  f"unpriced {stats['unpriced_tokens']:,}")
        print("API-equivalent estimate only. Account balance is not available.")
        if args.details:
            for row in output["sessions"]:
                print(f"{row['tokens']:>14,}  {row['title']}")
        for warning in collector.errors:
            print("Warning:", warning)
    return 1 if not entries and collector.errors else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

