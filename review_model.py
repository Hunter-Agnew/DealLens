"""Optional local CPU inference. Only parser-normalized labels enter the prompt."""

import hashlib
import os
import re
from pathlib import Path
from threading import Lock

SHA = "626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d"
_lock = Lock()
_runtime = None
LABEL = """Classify a financial metric by its label. Allowed categories: revenue (sales), ebitda (earnings before interest, taxes, depreciation and amortization), fcf (unlevered free cash flow), growth (annual growth rate of unlevered FCF), ask (asking enterprise value). For anything else including different metrics, use unknown. Output just one category."""


def load(path):
    from llama_cpp import Llama, LlamaGrammar

    if not path.is_file():
        raise ValueError("Missing weights")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise ValueError("Unexpected weights")
    grammar = LlamaGrammar.from_string(
        'root ::= "revenue" | "ebitda" | "fcf" | "growth" | "ask" | "unknown"',
        verbose=False,
    )
    return Llama(
        model_path=str(path),
        n_ctx=1024,
        n_threads=4,
        n_threads_batch=4,
        n_gpu_layers=0,
        seed=42,
        verbose=False,
    ), grammar


def predict(label):
    global _runtime
    if not re.fullmatch("[a-z ]{1,80}", label):
        raise ValueError("Unsupported label")
    with _lock:
        try:
            if _runtime is None:
                _runtime = load(Path(os.environ["DEALLENS_QWEN"]))
            model, grammar = _runtime
            prompt = f"<|im_start|>system\n{LABEL}<|im_end|>\n<|im_start|>user\n{label}<|im_end|>\n<|im_start|>assistant\n"
            result = model(
                prompt,
                grammar=grammar,
                temperature=0,
                max_tokens=12,
                stop=["<|im_end|>"],
            )
            return result["choices"][0]["text"].strip()
        except Exception as exc:
            raise RuntimeError("Local inference unavailable") from exc
