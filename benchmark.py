"""Reproducible format stress test. No network, training or external documents."""

import json
import random

from api import ROOT, Deal
from extractor import parse


def cases():
    rng = random.Random(42)
    labels = [
        ["Revenue", "EBITDA", "Unlevered free cash flow", "FCF growth", "Asking EV"],
        [
            "Net sales",
            "Adjusted EBITDA",
            "Unlevered FCF",
            "Annual FCF growth",
            "Asking enterprise value",
        ],
        ["Sales", "Annual EBITDA", "UFCF", "UFCF growth", "Enterprise value ask"],
        [
            "Total revenue",
            "EBITDA",
            "Unlevered cash flow",
            "Free cash flow growth",
            "Seller asking EV",
        ],
    ]
    variations = [
        (0, "Total revenues"),
        (2, "Unlevered free cash flows"),
        (3, "Annual FCF growth rate"),
        (4, "Asking enterprise valuation"),
        (1, "Annual EBITDA value"),
    ]
    for i in range(100):
        names = labels[i % 4].copy()
        values = [
            rng.randrange(40, 90),
            rng.randrange(10, 20),
            rng.randrange(3, 10),
            rng.randrange(-5, 20),
            rng.randrange(55, 155),
        ]
        if 40 <= i < 70:
            idx, new = variations[i % 5]
            names[idx] = new
        rows = [
            f"{key}: {v}" + ("%" if k == 3 else "")
            for k, (key, v) in enumerate(zip(names, values))
        ]
        units = "USD millions"
        if 70 <= i < 80:
            rows.pop(i % 5)
        elif 80 <= i < 90:
            rows.append(rows[i % 5])
        elif 90 <= i < 95:
            units = "USD thousands"
        elif i == 99:
            rows[1] = "Adjusted EBITD: 14"
        elif i >= 95:
            rows[3] = rows[3].rstrip("%")
        rng.shuffle(rows)
        company = f"Sample {i}"
        text = "\n".join(
            [
                f"Company: {company}",
                "Sector: Software",
                units,
                *rows,
                "Note: Annual renewals.",
            ]
        )
        expected = (
            dict(
                zip(["revenue", "ebitda", "fcf", "growth", "ask"], values),
                name=company,
                sector="Software",
                note="Annual renewals.",
            )
            if i < 70
            else None
        )
        yield text, expected


def evaluate(exact):
    counts = {
        "correct": 0,
        "wrong": 0,
        "abstained": 0,
        "invalid_rejected": 0,
        "invalid_accepted": 0,
    }
    for text, truth in cases():
        try:
            output = Deal.model_validate(parse(text, exact)).model_dump()
        except ValueError:
            output = None
        if truth is None:
            key = "invalid_rejected" if output is None else "invalid_accepted"
        elif output is None:
            key = "abstained"
        else:
            key = "correct" if output == truth else "wrong"
        counts[key] += 1
    return counts


if __name__ == "__main__":
    results = {
        name: evaluate(strict) for name, strict in [("exact", True), ("trigram", False)]
    }
    print(json.dumps(results, indent=2))
    (ROOT / "docs/benchmark.json").write_text(json.dumps(results, indent=2) + "\n")
