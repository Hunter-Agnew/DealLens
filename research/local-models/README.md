# DealLens | Stress test of local financial extraction

This offline experiment uses the DealLens parser and Deal schema from Hunter-Agnew/DealLens at 0cb77a1, with a hook to evaluate a model as the primary label mapper. The numbers always come from the source in the parser experiments. No hosted inference, secrets, cloud deployment or real client documents are needed.

## Reproduce

Use Python 3.12 in this directory. To replay saved predictions, install only pydantic from requirements.txt and run the following commands.

    python score.py
    python verify.py
    python report.py

To rerun inference, install requirements.txt in a virtual environment. For each entry in models.json, download the named public Q4_K_M GGUF file from https://huggingface.co/{model}/resolve/{revision}/{file.rfilename} subject to its model license. The four files total about 4.8 GB. Keep weights outside this directory. The runner verifies SHA-256 before loading and uses only the CPU.

    python corpus.py
    mv results previous-results
    mkdir results
    python run.py Qwen2.5-0.5B /path/to/qwen2.5-0.5b-instruct-q4_k_m.gguf
    python run.py Qwen2.5-1.5B /path/to/qwen2.5-1.5b-instruct-q4_k_m.gguf
    python run.py Qwen2.5-3B /path/to/qwen2.5-3b-instruct-q4_k_m.gguf
    python run.py SmolLM2-1.7B /path/to/SmolLM2-1.7B-Instruct-Q4_K_M.gguf
    python score.py
    python verify.py
    python report.py

Run each command from the package root. Existing JSONL rows are resumed by ID, so start with empty results when changing inputs, code or prompts. Retain the original results separately for comparison. Greedy decoding with seed 42, four CPU threads for the larger Qwens and five for the others, 1024-token context, ChatML and grammar constraints. Timing includes generation and prefix reuse, excludes weight loading and varies with host contention. Numerical kernels may change token choices across machines.

## Protocol

* The seed is 48310. The 1,000 new cases span 12 sectors. Each has a company, sector, currency header, metric block and note. Metric order, case, delimiters, dollar symbols, values and headings vary. Labels use the DealLens vocabulary, duplicated letters or synthetic paraphrases. Assignment is by construction, before inference. The benchmark treats all valid synonyms as equivalent within this simplified task. For example, turnover means sales and target enterprise value means asking EV here. A real analyst could require clarification.
* The original exact dictionary and trigram matcher share mandatory structural checks and a blocked-term list. The hybrid consults a model only for unresolved, unblocked labels. Mapper routes every unblocked label encountered to that model. Both stop at the first parser failure. Each model classifies the same 188 distinct lowercase labels once, including blocked terms for completeness. Only the label string reaches the model. Cached lookups are equivalent to a fixed dictionary for this run. The scores file lists lookups per case. Unanimous requires the three larger hybrids to return the same validated record.
* The separate full-text pilot uses the prior single-example JSON prompt and no parser. Each model reads the same 14 valid and 6 invalid documents selected before inference. Invalid examples cover three metric substitutions plus one each for currency, a duplicate and a missing percent sign. Missing fields and out-of-range values are outside this small pilot. The model sees only source text. Malformed, empty or schema-invalid JSON counts as a decline. Inspect raw generations for truncation and formatting errors.
* Correct requires all eight fields to match after schema validation. A wrong valid output can differ in text alone. Numeric errors count records with any changed metric, including growth. An unsafe acceptance is any schema-valid output for a deliberately invalid document. A rejection can happen for an unrelated reason.
* Cases share labels and templates, and the source format is controlled. The mix is deliberately difficult. Frequencies do not estimate deployment risk, and the full pilot cannot establish a model ranking. This is not an evaluation of OCR, tables, PDFs or actual investment memoranda.

An oracle check using the generator’s intended label mapping still rejects 23 valid cases. The existing blocked-term list catches “before” in the spelled-out definition of EBITDA. This places a ceiling of 677 correct on the unchanged parser paths. The full-text pilot bypasses that list.

Files include cases.json, model manifests, scripts, raw generations in results/, scored predictions in scores.json and a self-contained HTML viewer. No model weights are bundled.
