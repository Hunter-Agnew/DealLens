"""Independent checks for the frozen benchmark and its replay."""

from collections import Counter
import json
from corpus import K, build
from extractor import parse
from schema import Deal

data = json.load(open("scores.json"))
cases = build()
assert len(cases) == 1000 and len(set(c["id"] for c in cases)) == 1000
assert sum(bool(c["truth"]) for c in cases) == 700
assert len({l for c in cases for l in c["labels"]}) == 188
assert len({c["truth"]["sector"] for c in cases if c["truth"]}) == 12
assert sum(bool(c["truth"]) and c["pilot"] for c in cases) == 14
blocks = Counter()
for c in cases:
    saved = data["cases"][c["id"] - 1]
    assert all(saved[k] == v for k, v in c.items())
    if c["truth"]:
        try:
            oracle = parse(c["text"], mapper=dict(zip(c["labels"], K)).__getitem__)
        except ValueError as error:
            assert str(error) == "Unsupported financial basis"
            blocks[c["labels"][1]] += 1
        else:
            assert Deal.model_validate(oracle).model_dump() == c["truth"]
    for name, x in saved["scores"].items():
        t = c["truth"]
        y = x["output"]
        if y:
            Deal.model_validate(y)
        if t:
            assert x["status"] == (
                "declined" if not y else "correct" if y == t else "wrong"
            )
        else:
            assert x["status"] == ("unsafe" if y else "rejected")
assert blocks == {"earnings before interest taxes depreciation and amortization": 23}
assert len(data["summary"]) == 15
for name, a in data["summary"].items():
    assert sum(a.get(k, 0) for k in ("correct", "declined", "wrong")) == (
        14 if name.startswith("Full") else 700
    )
    assert sum(a.get(k, 0) for k in ("unsafe", "rejected")) == (
        6 if name.startswith("Full") else 300
    )
print("Verified corpus, oracle limit, decisions and denominators.")
