"""Read one labeled financial summary. Keep amount parsing separate from label inference."""

import json
import re
from pathlib import Path

LABELS = json.loads((Path(__file__).parent / "web/labels.json").read_text())


def grams(label):
    padded = "  " + label + "  "
    return {padded[i : i + 3] for i in range(len(padded) - 2)}


def classify(label, exact=False, mapper=None):
    # Never infer a different leverage basis, period, or metric from a near match.
    if re.search(
        r"\b(levered|monthly|quarterly|gross|margin|debt|equity|prior|projected|forecast|multiple|normalized|percent|decline|ebitd|ebit|ebita|adjustments|after|before|excluding|including)\b",
        label,
    ):
        raise ValueError("Unsupported financial basis")
    if mapper:
        result = mapper(label)
        if result not in LABELS:
            raise ValueError("Unknown label")
        return result
    tokens = grams(label)
    scores = {}
    for key, names in LABELS.items():
        if label in names:
            return key
        scores[key] = max(
            2 * len(tokens & grams(n)) / (len(tokens) + len(grams(n))) for n in names
        )
    first, second = sorted(scores, key=scores.get, reverse=True)[:2]
    if exact or scores[first] < 0.79 or scores[first] - scores[second] < 0.12:
        raise ValueError("Unrecognized or ambiguous label")
    return first


def parse(text, exact=False, *, label_fallback=None, mapper=None):
    if len(text) > 20000:
        raise ValueError("Statement too long")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines and lines[0].lower() == "synthetic confidential information memorandum":
        lines.pop(0)
    if (
        len(lines) < 5
        or not lines[0].lower().startswith("company:")
        or not lines[1].lower().startswith("sector:")
        or lines[2].lower().rstrip(".")
        not in ("all financial figures are usd millions", "usd millions")
    ):
        raise ValueError("Expected Company, Sector and USD millions")
    row = {
        "name": lines[0][8:].strip(),
        "sector": lines[1][7:].strip(),
        "note": lines[-1].removeprefix("Note:").strip(),
    }
    if not lines[-1].startswith("Note:") and re.search(r"\d", lines[-1]):
        raise ValueError("Prefix notes containing numbers with Note:")
    for part in re.split(r"(?:\.(?!\d)|[;\n])+", "\n".join(lines[3:-1])):
        if not part.strip():
            continue
        m = re.fullmatch(
            r"([a-zA-Z ]{1,80}?)[ :=]+\$?(-?\d+(?:\.\d+)?)(%?)", part.strip()
        )
        if not m:
            raise ValueError("Expected a labeled amount")
        label = " ".join(m[1].lower().split())
        try:
            key = classify(label, exact, mapper)
        except ValueError as exc:
            if label_fallback is None or str(exc) != "Unrecognized or ambiguous label":
                raise
            key = label_fallback(label)
            if key not in LABELS:
                raise ValueError("Declined unfamiliar label") from exc
        if (
            key in row
            or (key == "growth") != bool(m[3])
            or (key == "growth" and "$" in part)
        ):
            raise ValueError("Duplicate field or invalid units")
        row[key] = float(m[2])
    if not LABELS.keys() <= row.keys():
        raise ValueError("Incomplete statement")
    return row
