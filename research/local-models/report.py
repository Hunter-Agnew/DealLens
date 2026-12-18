from pathlib import Path
import json

data = json.loads(Path("scores.json").read_text())
page = Path("viewer.html").read_text()
Path("DealLens-1000.html").write_text(
    page.replace(
        "/*DATA*/", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    )
)
