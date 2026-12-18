# DealLens

**Which acquisition targets deserve a closer look, and which assumptions drive the result?**

DealLens turns a small set of company financials into a ranked acquisition pipeline. Each target has a five-year discounted cash flow model, a sensitivity table, a reproducible Monte Carlo simulation and a downloadable screening memo. All eight built-in companies are fictional. The dashboard and financial summary parser run offline without paid services, API keys or a cloud account.

![DealLens screening a fictional industrial services company](docs/dashboard.png)

## Try a two-minute screen

[Download DealLens.html](https://github.com/Hunter-Agnew/DealLens/raw/refs/heads/main/DealLens.html) and open it in a browser. No installation, sign-in, model key or network connection is required. To build it from source with Node 24, run the commands below and open **web/DealLens.html**.

~~~sh
cd web
npm ci
npm run build
npm test
cd ..
~~~

1. Select Alder Fieldworks. The seller asks $84M. The base case estimates $99.3M of enterprise value from $6.8M of current unlevered free cash flow.
2. Open **Sensitivity**. Check the bottom-left cell to see the effect of a higher discount rate and lower perpetual growth. Open **Cash flows** to see how much of the valuation depends on the terminal value.
3. Sort by **Highest DCF gap**. Change a growth assumption and watch the ordering change. Bookmark candidates and export a **Memo** to capture that scenario.
4. Choose **Import deals → Extract statement → Load sample statement → Extract locally**. Compare the preview with the source. Accept it or close the dialog to discard it.
5. To try the separate CSV workflow, reload the offline demo and import **examples/targets.csv**. Inspect the figures before accepting the batch. The offline build holds data in memory until reload. The API build saves accepted companies. Bookmarks and slider changes are session-only in both.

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

The browser and Python implementations share a [label dictionary](web/labels.json). The parser reads amounts and percentages using explicit units. For unfamiliar field names it compares overlapping three-character sequences with examples for each field using the Sørensen–Dice coefficient. It requires a score of at least 0.79 and a lead of at least 0.12 over the next field. This is deterministic fuzzy matching. There is no generative model.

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
