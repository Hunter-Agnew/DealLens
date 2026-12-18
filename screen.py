"""Batch screen a CSV with the same baseline assumptions as the dashboard."""

import argparse
from pathlib import Path

import pandas as pd

from api import Deal


def screen(path):
    data = pd.read_csv(path, keep_default_na=False)
    rows = [Deal.model_validate(r).model_dump() for r in data.to_dict("records")]
    frame = pd.DataFrame(rows)
    discounted = (1 + frame.growth / 100) / 1.12
    frame["modeled_ev"] = frame.fcf * (
        sum(discounted**i for i in range(1, 6)) + discounted**5 * 1.025 / (0.12 - 0.025)
    )
    frame["gap_pct"] = 100 * (frame.modeled_ev / frame.ask - 1)
    return frame.sort_values("gap_pct", ascending=False)[
        ["name", "ask", "modeled_ev", "gap_pct"]
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    print(screen(parser.parse_args().csv).round(2).to_string(index=False))
