"""Run the same 100 inputs through Python and the TypeScript demo."""

import json
import shutil
import subprocess

import pytest

from api import ROOT, safe_extract
from benchmark import cases


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node 24")
def test_local_parity():
    texts = [text for text, _ in cases()]
    expected = [safe_extract(text).get("deal") for text in texts]
    program = """
    import {extractWithReview} from './extract.ts';
    import {readFileSync} from 'node:fs';
    const docs=JSON.parse(readFileSync(0,'utf8'));
    console.log(JSON.stringify(docs.map(text=>{
      try{return extractWithReview(text).deal}catch{return null}
    })));
    """
    run = subprocess.run(
        ["node", "--input-type=module", "-e", program],
        cwd=ROOT / "web",
        text=True,
        input=json.dumps(texts),
        capture_output=True,
        check=True,
    )
    assert json.loads(run.stdout) == expected


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node 24")
def test_saved_review_parity(monkeypatch):
    monkeypatch.delenv("DEALLENS_QWEN", raising=False)
    cases = json.loads((ROOT / "research/local-models/cases.json").read_text())
    program = """
    import {extractWithReview} from './extract.ts';
    import {readFileSync} from 'node:fs';
    const docs=JSON.parse(readFileSync(0,'utf8'));
    console.log(JSON.stringify(docs.map(t=>{
      try{const {deal,suggestions}=extractWithReview(t);return [deal,suggestions]}catch{return null}
    })));
    """
    js = json.loads(
        subprocess.run(
            ["node", "--input-type=module", "-e", program],
            cwd=ROOT / "web",
            input=json.dumps([c["text"] for c in cases]),
            text=True,
            capture_output=True,
            check=True,
        ).stdout
    )
    assert len(js) == len(cases) == 1000
    counts = [0, 0]
    for case, output in zip(cases, js):
        result = safe_extract(case["text"])
        if "deal" in result:
            assert output == [case["truth"], result.get("suggestions", [])]
            assert result["deal"] == case["truth"]
            counts[int("suggestions" in result)] += 1
        else:
            assert output is None
    assert counts == [371, 267]
