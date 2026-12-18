import json
import statistics
from collections import Counter
from pathlib import Path

from corpus import build
from extractor import LABELS, parse
from schema import Deal

MONEY = ["revenue", "ebitda", "fcf", "growth", "ask"]


def score(c, fn):
    try:
        row = Deal.model_validate(fn()).model_dump()
    except ValueError:
        row = None
    t = c["truth"]
    if t is None:
        status = "rejected" if row is None else "unsafe"
    elif row is None:
        status = "declined"
    elif row == t:
        status = "correct"
    else:
        status = "wrong"
    return dict(
        status=status,
        output=row,
        changed=[k for k in MONEY if row and t and row[k] != t[k]],
    )


def evaluate(models):
    cases = json.load(open("cases.json"))
    assert cases == build()
    labels = {l for c in cases for l in c["labels"]}
    pilot = {c["id"] for c in cases if c["pilot"]}
    assert len(pilot) == 20
    times = {}
    data = {}
    for model in models:
        data[model] = {}
        for mode, keys in [("labels", labels), ("full", pilot)]:
            rows = [json.loads(line) for line in open(f"results/{model}-{mode}.jsonl")]
            assert len(rows) == len(keys) and keys == {r["id"] for r in rows}
            if mode == "labels":
                assert all(r["raw"] in [*LABELS, "unknown"] for r in rows)
            times[model + " " + mode] = round(
                statistics.median(r["ms"] for r in rows), 1
            )
            data[model][mode] = {r["id"]: r["raw"] for r in rows}
    for c in cases:
        t = c["text"]
        p = c["scores"] = {
            "Exact": score(c, lambda: parse(t, True)),
            "Fuzzy": score(c, lambda: parse(t)),
        }
        for name, db in data.items():
            for mode in ["Hybrid", "Mapper"]:
                calls = []

                def lookup(label):
                    calls.append(label)
                    return db["labels"][label]

                result = score(
                    c,
                    lambda: parse(
                        t,
                        **{
                            ("label_fallback" if mode == "Hybrid" else "mapper"): lookup
                        },
                    ),
                )
                result["calls"] = calls
                p[mode + " " + name] = result
                if mode == "Hybrid" and p["Fuzzy"]["output"]:
                    assert result["output"] == p["Fuzzy"]["output"]
            if c["pilot"]:
                p["Full " + name] = score(c, lambda: json.loads(db["full"][c["id"]]))
        if len(data) == 4:
            votes = [p["Hybrid " + n]["output"] for n in data if n != "Qwen2.5-0.5B"]
            p["Unanimous"] = score(
                c, lambda: votes[0] if votes.count(votes[0]) == 3 else None
            )
    summary = {}
    for k in dict.fromkeys(k for c in cases for k in c["scores"]):
        rows = [c["scores"][k] for c in cases if k in c["scores"]]
        summary[k] = dict(
            Counter(x["status"] for x in rows),
            numeric_errors=sum(bool(x["changed"]) for x in rows),
            using_model=sum(bool(x.get("calls")) for x in rows),
            unique_labels=len({l for x in rows for l in x.get("calls", [])}),
        )
        print(k, summary[k])
    return dict(
        summary=summary,
        times=times,
        cases=sorted(cases, key=lambda c: c["id"]),
        models=data,
    )


if __name__ == "__main__":
    report = evaluate(json.load(open("models.json")))
    Path("scores.json").write_text(
        json.dumps(report, ensure_ascii=True, separators=(",", ":"))
    )
