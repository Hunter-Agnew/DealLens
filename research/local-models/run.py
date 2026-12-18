import hashlib
import json
import sys
import time
from pathlib import Path

from llama_cpp import Llama, LlamaGrammar

from prompts import GRAMMAR, LABEL, SYSTEM


def run(name, path):
    spec = json.load(open("models.json"))[name]
    with open(path, "rb") as f:
        if (
            hashlib.file_digest(f, "sha256").hexdigest()
            != spec["file"]["lfs"]["sha256"]
        ):
            raise ValueError("Model checksum mismatch")
    model = Llama(
        model_path=str(path),
        n_ctx=1024,
        n_threads=4 if name in ("Qwen2.5-1.5B", "Qwen2.5-3B") else 5,
        n_threads_batch=4 if name in ("Qwen2.5-1.5B", "Qwen2.5-3B") else 5,
        n_gpu_layers=0,
        seed=42,
        verbose=False,
    )
    cases = json.load(open("cases.json"))
    labels = sorted({s for c in cases for s in c["labels"]})
    for mode, system, grammar, inputs, limit in [
        (
            "labels",
            LABEL,
            'root ::= "revenue" | "ebitda" | "fcf" | "growth" | "ask" | "unknown"',
            [(s, s) for s in labels],
            12,
        ),
        (
            "full",
            SYSTEM,
            GRAMMAR,
            [(c["id"], c["text"]) for c in cases if c["pilot"]],
            130,
        ),
    ]:
        g = LlamaGrammar.from_string(grammar, verbose=False)
        dest = Path("results") / f"{name}-{mode}.jsonl"
        done = (
            {json.loads(line)["id"] for line in dest.open()} if dest.exists() else set()
        )
        with dest.open("a") as out:
            for key, text in inputs:
                if key in done:
                    continue
                prompt = f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{text}<|im_end|>\n<|im_start|>assistant\n"
                start = time.perf_counter()
                r = model(
                    prompt,
                    grammar=g,
                    temperature=0,
                    max_tokens=limit,
                    stop=["<|im_end|>"],
                )
                print(
                    json.dumps(
                        dict(
                            id=key,
                            raw=r["choices"][0]["text"],
                            ms=round(1000 * (time.perf_counter() - start), 3),
                            stop=r["choices"][0]["finish_reason"],
                        )
                    ),
                    file=out,
                    flush=True,
                )


if __name__ == "__main__":
    # Serialize concurrent launches of the same model on POSIX.
    if sys.platform == "win32":
        run(*sys.argv[1:])
    else:
        import fcntl

        name = sys.argv[1]
        if name not in json.load(open("models.json")):
            raise ValueError("Unknown model")
        with open(Path("results") / (name + ".lock"), "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            run(*sys.argv[1:])
