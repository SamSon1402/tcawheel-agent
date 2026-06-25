"""Run a weekly review from the command line and print the result."""
from __future__ import annotations

import argparse

from tcawheel.agent import run_weekly_review


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the TCAWheel weekly venue review.")
    parser.add_argument("--strategy", default="EU_lowtouch_wheel")
    args = parser.parse_args()

    result = run_weekly_review(args.strategy)

    print(f"\n=== Weekly venue review — {result.strategy} ===")
    print(f"shortfall: {result.current.expected_shortfall_bps} -> "
          f"{result.proposed.expected_shortfall_bps} bps")
    print(f"projected saving: {result.projected_saving_bps} bps "
          f"({'material' if result.saving_is_material else 'immaterial'})\n")
    for c in result.changes:
        print(f"  [{c.action:>5}] {c.description}   ({c.driver})")
    print(f"\n{result.narrative}\n")


if __name__ == "__main__":
    main()
