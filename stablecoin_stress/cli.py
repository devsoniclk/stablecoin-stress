from __future__ import annotations
import argparse, json, sys
from . import __version__
from .sim import coverage, run


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="stablecoin-stress", description="Stress test stablecoin reserves against redemption runs.")
    ap.add_argument("reserves", help="JSON: supply and assets (amount, settle_hours, haircut)")
    ap.add_argument("scenarios", help="JSON list of run scenarios")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    res, scens = json.load(open(a.reserves)), json.load(open(a.scenarios))
    out = [run(res, s) for s in scens]
    if a.format == "json":
        print(json.dumps(out, indent=2)); return 0 if all(r["survived"] for r in out) else 1
    if res.get("note"):
        print(f"data: {res['note']}\n")
    sup = res["supply"]
    print(f"supply {sup:,.0f}  backing {sum(x['amount'] for x in res['assets']) / sup:.1%}  "
          f"same-day coverage {coverage(res, 0):.1%}  24h coverage {coverage(res, 24):.1%}\n")
    print(f"{'SCENARIO':34} {'DEMAND':>8} {'RESULT':>18} {'FIRE-SALE LOSS':>15} {'BACKING AFTER':>14}")
    for r in out:
        res_txt = "survived" if r["survived"] else f"short at hour {r['first_shortfall_hour']}"
        print(f"{r['scenario'][:34]:34} {r['demand_total'] / sup:8.1%} {res_txt:>18} {r['fire_sale_loss']:15,.0f} {r['backing_ratio_after']:14.1%}")
    return 0 if all(r["survived"] for r in out) else 1


if __name__ == "__main__":
    sys.exit(main())
