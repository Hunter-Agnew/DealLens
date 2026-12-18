# DealLens

**Which companies are worth a closer look at the seller’s asking price?**

I built an interactive dashboard that compares eight fictional companies. You can change a company’s expected growth, see how its estimated value changes and export a summary of your assumptions.

Take Alder Fieldworks. The seller wants **$84 million**. The model estimates **$99.3 million** under the starting assumptions. How much would growth have to slow before that difference disappeared?

[Download the offline demo](https://github.com/Hunter-Agnew/DealLens/raw/refs/heads/main/DealLens.html) · [View the dashboard](docs/dashboard.png) · [See how I tested AI-assisted imports](#qwen-review-and-the-1000-document-benchmark)

![DealLens dashboard showing a fictional company’s asking price, estimated value and cash flows](docs/dashboard.png)

## Try a two-minute screen

Open the downloaded HTML file in a browser. The demo runs offline without an account or installation.

1. Select **Alder Fieldworks** and lower the growth estimate. Watch what happens to the gap between the estimated value and the asking price.
2. Open **Sensitivity** to see how different assumptions affect the result. Open **Cash flows** to see how much of the estimate depends on cash flows beyond the first five years.
3. Sort by **Highest DCF gap** to compare the companies. Bookmark a candidate and export a **Memo** to share the scenario.

## Import a financial summary

When two reports use different names for the same figure, the app can suggest a match. It shows you the original wording and the amount so you can check both before saving.

1. Choose **Import deals → Extract statement → Load sample statement → Extract locally**. Compare the preview with the source. Accept it or close the dialog to discard it.
2. To try the separate CSV workflow, reload the offline demo and import **examples/targets.csv**. Inspect the figures before accepting the batch. The offline build holds data in memory until reload. The API build saves accepted companies. Bookmarks and slider changes are session-only in both.

## Qwen review and the 1,000-document benchmark

[Open the experiment](research/local-models/) · [Download the interactive report](https://github.com/Hunter-Agnew/DealLens/raw/refs/heads/main/research/local-models/DealLens-1000.html) · [Inspect the test cases](research/local-models/cases.json)

**Try it offline.** Choose **Import deals → Extract statement → Try Qwen review → Extract locally**. Look for “Annual EBITDA value” in the source. The preview shows the proposed metric and its $9M amount. Verify the match to enable **Add to pipeline**. Editing the source resets approval. Close the dialog to discard the draft.

The parser reads the numbers. If fuzzy matching cannot identify a label, Qwen2.5-3B-Instruct can suggest a field for review. The browser and default Python service use [saved predictions](web/review.json) from a local run. An unseen label outside the parser and saved vocabulary stays unresolved. No model download is needed for the demo.

### What the model added

I generated 1,000 structured summaries across 12 sectors, including 300 that should be rejected. Each model classified 188 distinct labels once. The parser reused those mappings across documents. A correct record matches all eight fields.

| Method | Correct / 700 valid | Declined / 700 valid | Accepted / 300 invalid |
| --- | ---: | ---: | ---: |
| Exact dictionary | 200 | 500 | 0 |
| Fuzzy matching | 371 | 329 | 0 |
| Fuzzy + Qwen 0.5B | 514 | 186 | 42 |
| Fuzzy + SmolLM2 1.7B | 386 | 314 | 6 |
| Fuzzy + Qwen 1.5B | 544 | 156 | 60 |
| **Fuzzy + Qwen 3B** | **638** | **62** | **18** |
| Agreement among the three larger hybrids | 386 | 314 | 0 |

Qwen 3B proposed **285 additional records**. Of those, 267 matched the complete source and 18 confused a related financial measure with the requested one. For example, operating income became EBITDA. This is why the user must check the mapping before importing a suggestion.

After scoring, I blocked the three observed substitutions in the app. The [regression test](tests/test_parity.py) compares the browser and Python paths on the same cases. Its results reflect tuning on these examples. The table preserves the original experiment. Repeated labels, synthetic amounts and a fixed format limit generalization.

In a separate full-document pilot, each model generated JSON from the same 20 summaries. Qwen 3B matched 12 of 14 valid records and accepted five of six invalid ones. The [raw generations](research/local-models/results/) include all 80 attempts.

### Optional live CPU inference

Use the [Python environment described below](#run-the-api-locally). Install the optional runtime with `python -m pip install llama-cpp-python==0.3.38`. Place the [pinned Q4_K_M weights](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/blob/7dabda4d13d513e3e842b20f0d435c732f172cbe/qwen2.5-3b-instruct-q4_k_m.gguf) outside the repository. Review the model license before use. Start the server with the following command.

~~~sh
DEALLENS_QWEN=/absolute/path/to/qwen2.5-3b-instruct-q4_k_m.gguf python -m uvicorn api:app --host 127.0.0.1 --port 8000
~~~

The first unresolved label loads the verified model. Only normalized label text is passed to inference. The runtime is optional and runs without an API key. Use the single-process API for live testing. The supplied Compose stack uses saved predictions.

## Build the dashboard from source

Use Node 24. These commands build both versions of the dashboard and run the frontend tests. Open **web/DealLens.html** for the standalone version.

~~~sh
cd web
npm ci
npm run build
npm test
cd ..
~~~

## Run the API locally

Use Python 3.12. Build the frontend first. The generated **web/index.html** expects FastAPI at the same origin.

~~~sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m pytest -q
python screen.py examples/targets.csv
python -m uvicorn api:app --host 127.0.0.1 --port 8000
~~~

Visit http://127.0.0.1:8000. The default store is SQLite. The pandas command ranks CSV targets at the default discount and terminal rates. Aspen Devices should show $91.10M of EV and a 26.53% gap.

### PostgreSQL, pgvector and background jobs

With Docker Compose installed, run the following from the repository root. Keep the password for subsequent runs with the same database volume.

~~~sh
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
docker compose up --build
~~~

The API listens on localhost port 8000. PostgreSQL and Redis stay on the Compose network. To stop the stack while keeping imported records, run **docker compose down**. For repeatable startup, store a generated hex password as POSTGRES_PASSWORD in an untracked .env file.

- **GET /api/deals** returns the pipeline.
- **POST /api/deals** accepts 1–100 reviewed records. JSON requests are limited to 1 MiB. A duplicate company name rolls back the entire batch.
- **POST /api/search** takes a JSON object with a text field. It ranks company, sector and note tokens via 512-dimensional hashed term counts and cosine similarity. PostgreSQL uses pgvector and SQLite uses NumPy. This is lexical matching. Hash collisions can occur and synonyms may be missed.
- **POST /api/extract** parses labeled summaries locally. With REDIS_URL configured it returns a job ID for **GET /api/jobs/{id}**. Otherwise extraction runs inline.

## Local extraction benchmark

The browser and Python implementations share a [label dictionary](web/labels.json). The parser reads amounts and percentages using explicit units. For unfamiliar field names it compares overlapping three-character sequences with examples for each field using the Sørensen–Dice coefficient. It requires a score of at least 0.79 and a lead of at least 0.12 over the next field. This original 100-case baseline runs deterministic matching alone, before the optional review step.

| Method | Correct complete summaries / 70 valid | Valid declined | Wrong accepted | Invalid rejected / 30 |
| --- | ---: | ---: | ---: | ---: |
| Exact dictionary | 40 | 30 | 0 | 30 |
| Dictionary + trigram matching | 64 | 6 | 0 | 30 |

[Reproduce the benchmark](benchmark.py) with `python benchmark.py`. [Raw results](docs/benchmark.json) and [cross-language parity test](tests/test_parity.py) are included. Use Node 24 for the parity test. Each accepted result must match all eight fields.

These are 100 generated regression cases with synthetic amounts and shuffled labels. Forty valid inputs use dictionary labels. Thirty use five variations repeated six times each. The six declined cases all use “Annual EBITDA value”. The 30 invalid inputs include duplicate and missing fields, incorrect units, missing percent signs and a different earnings metric. This small test measures format handling. It does not estimate accuracy on actual filings.

Use [the sample statement](examples/statement.txt) as a template. Provide a single company, sector, USD millions declaration, five labeled financial metrics and a final note. Prefix notes containing numbers with `Note:`. PDFs, tables spanning multiple periods, currency conversion and unlabeled prose are outside scope. Review each figure before accepting it.

## AWS concepts tested offline

[The storage test](tests/test_storage.py) reads settings from a [CloudFormation reference template](infra/demo-bucket.yaml) and exercises S3 through boto3 and Moto with outbound sockets blocked. It verifies public-access settings, default AES-256 encryption configuration, object versioning and retrieval of an earlier revision. It uses dummy credentials and an in-memory service. No AWS upload command or provisioning step runs. The test does not validate live IAM, encryption at rest or CloudFormation deployment.

Run `python -m pytest -q tests/test_storage.py` with the test dependencies installed. Keep the template as documentation. Manually provisioning it would create real resources.

## Inputs and model

Use a plain comma-delimited row with the header below. The browser importer accepts commas only in the final note and does not interpret CSV quoting. Supply dollar amounts in USD millions, and enter 10 for 10% annual FCF growth.

~~~text
name,sector,revenue,ebitda,fcf,growth,ask,note
~~~

The screen focuses on cash-generating businesses. It requires positive asking enterprise value and 0.01 ≤ FCF ≤ EBITDA ≤ revenue, with a $1 trillion cap and annual growth from −20% to 50%. These are scope restrictions. Real cash flows can fall outside them.

For each year t from 1 through 5, forecast FCF(t) = FCF(0) × (1 + growth)^t. Enterprise value equals the sum of discounted cash flows plus the discounted perpetuity FCF(5) × (1 + g) / (WACC − g). Rates are decimals in this formula. WACC must exceed perpetual growth g. DCF gap = EV / asking EV − 1. The sensitivity grid varies both rates around the selected case. The asking multiple is asking EV / EBITDA.

The simulation starts from the same cash flow, samples independent annual growth rates using a seeded Box–Muller transform, and floors each rate at −90%. Volatility is in percentage points. Discount rate and terminal growth stay fixed. The histogram folds the bottom and top 0.5% into its edge bins. The share above ask is conditional on these inputs. It is neither a market-calibrated probability nor a forecast of investor return. The model omits leverage, net debt, exit financing, correlated downturns and separately forecast capex or working capital. Input FCF must already reflect reinvestment.

## Engineering and verification

- React and TypeScript handle the dashboard. The valuation module in **web/model.ts** has no UI dependencies. **web/model.test.mjs** tests a closed-form perpetuity, spread constraints, simulation reproducibility and zero-volatility convergence.
- FastAPI validates financials independently. **tests/test_api.py** covers batch rollback, lookup, local extraction and the pandas screen. Run tests only against a disposable database because they insert fixtures.
- GitHub Actions builds both web bundles, runs the suites, checks Compose startup and compares the rebuilt demo with the checked-in HTML. No application is automatically published.

## Design tradeoff

An analyst can inspect and reject a proposed import before it affects a valuation. Deterministic calculations make it possible to reproduce a screen without retaining the source document or paying per request. Read [the security notes](SECURITY.md) before running the optional local service.
