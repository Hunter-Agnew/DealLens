import json
import random

from extractor import LABELS
from schema import Deal

K = list(LABELS)
NEW = [
    "annual sales|total net sales|yearly sales|turnover|full year revenue|sales revenue|top line|revenue for the year",
    "annual ebitda value|full year ebitda|ebitda for the year|ebitda amount|yearly ebitda|operating ebitda|earnings before interest taxes depreciation and amortization",
    "free cash flow to firm|fcff|annual unlevered fcf|unleveraged free cash flow|unlevered free cashflow|free cash flow to the firm|yearly ufcf",
    "ufcf growth rate|yearly growth in ufcf|annual unlevered fcf growth|growth in free cash flow|fcff growth|annual growth in unlevered free cash flow|fcf growth rate",
    "requested enterprise value|seller ev ask|target enterprise value|enterprise value sought|ev asking price|seller asking enterprise value|ev ask",
]
BAD = [
    "net income|recurring revenue|service revenue|sales returns|revenue per employee",
    "operating income|ebit|gross profit|ebitda addbacks|prior ebitda",
    "operating cash flow|levered fcf|cash balance|free cash flow to equity|cash from operations",
    "sales growth|revenue growth|tax rate|ebitda growth|inflation rate",
    "equity value|net debt|purchase fees|book value|last transaction ev",
]


def build():
    r = random.Random(48310)
    pick = r.choice
    cases = []
    for group, count in [
        ("standard", 200),
        ("typo", 150),
        ("one synonym", 200),
        ("many synonyms", 150),
        ("different metric", 150),
        ("missing", 30),
        ("duplicate", 30),
        ("currency", 30),
        ("percent", 30),
        ("range", 30),
    ]:
        for j in range(count):
            i = j % 5
            labels = [pick(LABELS[k]) for k in K]
            if group == "typo":
                word = labels[i]
                pos = pick([n for n, c in enumerate(word) if c != " "])
                labels[i] = word[:pos] + word[pos] + word[pos:]
            if group in ["one synonym", "many synonyms"]:
                for n in (
                    [i]
                    if group == "one synonym"
                    else r.sample(range(5), r.randint(2, 5))
                ):
                    labels[n] = pick(NEW[n].split("|"))
            if group == "different metric":
                labels[i] = BAD[i].split("|")[(j // 5) % 5]
            rev = round(r.uniform(8, 2900), 2)
            eb = round(rev * r.uniform(0.06, 0.48), 2)
            vals = [
                rev,
                eb,
                round(eb * r.uniform(0.15, 0.95), 2),
                round(r.uniform(-12, 28), 2),
                round(eb * r.uniform(3, 20), 2),
            ]
            name = (
                pick(
                    [
                        "Amber",
                        "Pine",
                        "Rowan",
                        "Coral",
                        "Mesa",
                        "Swift",
                        "Harbor",
                        "Vertex",
                        "Flint",
                        "Zenith",
                    ]
                )
                + " "
                + pick(["Works", "Labs", "Group", "Partners", "Systems", "Services"])
                + " "
                + str(len(cases) + 1)
            )
            sector = pick(
                [
                    "Payments",
                    "Industrial",
                    "Health IT",
                    "Logistics",
                    "Energy",
                    "Insurance",
                    "Education",
                    "Consumer",
                    "SaaS",
                    "Telecom",
                    "Food",
                    "Materials",
                ]
            )
            note = pick(
                [
                    "Top client accounts for 18% of sales.",
                    "Renewals due in 2027.",
                    "Two facilities.",
                    "New capacity online.",
                    "Check the $4m capex plan.",
                    "Pilot in 3 regions.",
                    "Seasonal demand.",
                    "Customer churn fell 2%.",
                ]
            )
            truth = (
                Deal(
                    name=name, sector=sector, note=note, **dict(zip(K, vals))
                ).model_dump()
                if len(cases) < 700
                else None
            )
            if group == "range":
                vals[2] = eb + 1
            lines = []
            for n, (label, v) in enumerate(zip(labels, vals)):
                unit = ("%" if group != "percent" else "") if n == 3 else ""
                money = pick(["", "$"]) if n != 3 else ""
                lines.append(
                    pick([str.title, str.upper, str.lower])(label)
                    + pick([": ", " = ", " "])
                    + money
                    + str(v)
                    + unit
                )
            if group == "missing":
                lines.pop(i)
            if group == "duplicate":
                lines.append(lines[i])
            r.shuffle(lines)
            head = pick(["", "Synthetic Confidential Information Memorandum\n"])
            currency = (
                "EUR millions"
                if group == "currency"
                else pick(["USD millions", "All financial figures are USD millions."])
            )
            body = pick(["\n", "; ", ". ", "\n\n"]).join(lines)
            source = f"{head}Company: {name}\nSector: {sector}\n{currency}\n{body}\nNote: {note}"
            cases.append(
                dict(
                    id=len(cases) + 1,
                    group=group,
                    text=source,
                    truth=truth,
                    labels=labels
                    if group != "missing"
                    else labels[:i] + labels[i + 1 :],
                    pilot=j
                    in random.Random(709 + len(group)).sample(
                        range(count),
                        count // 50
                        if count >= 100
                        else int(group in ["duplicate", "currency", "percent"]),
                    ),
                )
            )
    r.shuffle(cases)
    assert len({c["text"] for c in cases}) == 1000
    return cases


if __name__ == "__main__":
    json.dump(build(), open("cases.json", "w"), indent=1)
