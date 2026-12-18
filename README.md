# DealLens

**Which acquisition targets deserve a closer look, and which assumptions drive the result?**

DealLens turns a small set of company financials into a ranked acquisition pipeline. Each target has a five-year discounted cash flow model, a sensitivity table, a reproducible Monte Carlo simulation and a downloadable screening memo. All eight built-in companies are fictional.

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
4. Import **examples/targets.csv**. Inspect the figures before accepting the batch. The offline build holds data in memory until reload. The API build saves accepted companies. Bookmarks and slider changes are session-only in both.

## Run the API locally

Use Python 3.12. Build the frontend first. The generated **web/index.html** expects FastAPI at the same origin.

~~~sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pytest httpx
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

- **GET /api/deals** returns the pipeline and extraction availability.
- **POST /api/deals** accepts 1–100 reviewed records. JSON requests are limited to 1 MiB. A duplicate company name rolls back the entire batch.
- **POST /api/search** takes a JSON object with a text field. It ranks company, sector and note tokens via 512-dimensional hashed term counts and cosine similarity. PostgreSQL uses pgvector and SQLite uses NumPy. This is lexical matching. Hash collisions can occur and synonyms may be missed.
- **POST /api/extract** processes pasted text with Claude. With REDIS_URL configured it returns a job ID for **GET /api/jobs/{id}**. Otherwise extraction runs inline.

### Optional Claude extraction

Set ANTHROPIC_API_KEY and CLAUDE_MODEL to an authorized key and model ID in the server environment before startup. In Compose, set both for the API and worker via the supplied environment mapping. Choose **Import deals → Use Claude on pasted text**, paste **examples/statement.txt** and review the output. The app checks schema, numeric bounds and an exact source quote. A matching quote does not establish that every figure is correct. Review the numbers against the original before adding a target. No AI output goes directly into a saved valuation.

Only the explicit extraction action transmits pasted text to Anthropic and may incur charges. Queued text passes through Redis. Task results expire after five minutes. Use synthetic data. This local demonstration lacks user authentication, tenant isolation, rate limiting and an audit trail. Do not expose the API publicly or store confidential deal material.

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
- FastAPI validates financials independently. **tests/test_api.py** covers batch rollback, lookup, mocked extraction and the pandas screen. Run tests only against a disposable database because they insert fixtures.
- GitHub Actions builds both web bundles, runs the suites, checks Compose startup and uploads the offline HTML artifact. No application is automatically published.
- **infra/demo-bucket.yaml** defines optional private, versioned AWS S3 storage. With an existing private bucket, scoped AWS credentials and the AWS CLI, set DEALLENS_BUCKET and run **sh infra/archive.sh** to archive the offline build by commit. No source documents or database are uploaded. AWS storage may incur charges. The template retains the bucket on deletion.

## Design tradeoff

Projects involving financial documents need a clear boundary between extraction and valuation. Here the analyst can inspect and reject the model response. Deterministic code handles all financial calculations. Comparing changing assumptions with the same random draws isolates the effect of the assumption change.
