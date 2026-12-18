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
    import {extract} from './extract.ts';
    import {readFileSync} from 'node:fs';
    const docs=JSON.parse(readFileSync(0,'utf8'));
    console.log(JSON.stringify(docs.map(text=>{
      try{return extract(text)}catch{return null}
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
