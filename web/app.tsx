import { useEffect, useState, useMemo } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  Search,
  Bookmark,
  Plus,
  Download,
  RotateCcw,
  X,
  ArrowUpRight,
  ChartNoAxesCombined,
  BookOpen,
} from "lucide-react";
import {
  type Deal,
  type Params,
  validate,
  assumptions,
  dcf,
  simulate,
  fields,
} from "./model";
import { extractWithReview, type Suggestion } from "./extract";
import seed from "./deals.json";
declare const SERVER: boolean;
const money = (v: number) => "$" + v.toFixed(1) + "M";
const pct = (v: number) => (v > 0 ? "+" : "") + v.toFixed(1) + "%";
const sample =
  "Aspen Devices,Healthcare,42,9,6,11,72,Hospital supply contracts renew in June.";
function download(name: string, body: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([body], { type: "text/plain" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
async function api(url: string, body?: unknown) {
  const res = await fetch(
    "/api/" + url,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const obj = await res.json();
  if (!res.ok)
    throw Error(
      typeof obj.detail === "string"
        ? obj.detail
        : "Could not validate data. Check each field.",
    );
  return obj;
}
function App() {
  const [deals, setDeals] = useState<Deal[]>(seed),
    [name, pick] = useState(seed[0].name),
    [query, search] = useState(""),
    [saved, save] = useState<string[]>([]),
    [order, rank] = useState("default"),
    [only, filter] = useState(false),
    [tab, select] = useState(0),
    [modal, open] = useState(""),
    [input, edit] = useState(""),
    [error, warn] = useState(""),
    [busy, wait] = useState(false),
    [hits, match] = useState<string[] | null>(null),
    [suggestions, suggest] = useState<Suggestion[]>([]),
    [approved, approve] = useState(false),
    [live, setLive] = useState(false),
    [review, preview] = useState<Deal[]>([]),
    [models, change] = useState<Record<string, Params>>({});
  useEffect(() => {
    if (SERVER)
      api("deals")
        .then((r) => {
          setDeals(r.deals);
        })
        .catch((e) => warn(String(e)));
  }, []);
  const d = deals.find((x) => x.name === name) ?? deals[0],
    p = Object.hasOwn(models, d.name) ? models[d.name] : assumptions(d);
  const v = dcf(d.fcf, p),
    m = useMemo(() => simulate(d, p), [d, p.growth, p.wacc, p.vol, p.terminal]);
  const score = (row: Deal) => {
    const params = Object.hasOwn(models, row.name)
      ? models[row.name]
      : assumptions(row);
    if (order === "gap") return dcf(row.fcf, params).ev / row.ask - 1;
    if (order === "margin") return row.ebitda / row.revenue;
    if (order === "multiple") return -row.ask / row.ebitda;
    return 0;
  };
  const shown = deals
    .filter(
      (x) =>
        (!only || saved.includes(x.name)) &&
        (hits
          ? hits.includes(x.name)
          : [x.name, x.sector, x.note]
              .join(" ")
              .toLowerCase()
              .includes(query.trim().toLowerCase())),
    )
    .sort((a, b) =>
      hits ? hits.indexOf(a.name) - hits.indexOf(b.name) : score(b) - score(a),
    );
  const toggle = () =>
    save(
      saved.includes(d.name)
        ? saved.filter((a) => a !== d.name)
        : [...saved, d.name],
    );
  const set = (params: Params) => change({ ...models, [d.name]: params });
  const gap = (v.ev / d.ask - 1) * 100;
  const memo = () =>
    download(
      "DealLens-memo.txt",
      [
        "DEALLENS   /   SCREENING MEMO     " +
          new Date().toISOString().slice(0, 10),
        d.name + " • " + d.sector,
        "USD millions • " +
          (seed.some((x) => x.name === d.name)
            ? "Synthetic example"
            : "User input, unverified"),
        d.note,
        "Revenue " +
          money(d.revenue) +
          " | EBITDA " +
          money(d.ebitda) +
          " | Unlevered FCF " +
          money(d.fcf),
        "Asking EV " +
          money(d.ask) +
          " | EV/EBITDA " +
          (d.ask / d.ebitda).toFixed(2) +
          "x",
        "Modeled EV " + money(v.ev) + " | Gap to ask " + pct(gap),
        "FCF growth " +
          p.growth +
          "% | WACC " +
          p.wacc +
          "% | Terminal growth " +
          p.terminal +
          "% | Annual volatility " +
          p.vol +
          "pp",
        "Year 1–5 FCF   " + v.flows.map(money).join(" / "),
        "PV of terminal value " +
          money(v.tv) +
          " (" +
          ((100 * v.tv) / v.ev).toFixed(1) +
          "% of EV)",
        "5,000 simulated EVs • P10 / P50 / P90   " +
          [m.p10, m.p50, m.p90].map(money).join(" / "),
        (100 * m.above).toFixed(1) +
          "% of paths exceed ask. Conditional model output, not an observed probability.",
        "Diligence: verify cash conversion, customer concentration and renewal terms. Reconcile net debt before deriving equity value.",
      ].join("\n\n"),
    );
  function resetReview() {
    preview([]);
    suggest([]);
    approve(false);
    warn("");
  }
  function show(title: string) {
    open(title);
    edit("");
    resetReview();
    warn("");
  }
  async function processInput() {
    wait(true);
    warn("");
    try {
      if (review.length) {
        if (suggestions.length && !approved)
          throw Error("Verify the suggested mappings first.");
        const names = [...deals, ...review].map((x) =>
          x.name.toLowerCase().trim(),
        );
        if (new Set(names).size !== names.length)
          throw Error("A company with that name already exists.");
        if (SERVER) await api("deals", review);
        setDeals([...review, ...deals]);
        pick(review[0].name);
        filter(false);
        search("");
        match(null);
        select(0);
        show("");
      } else if (modal === "Extract statement") {
        let result = SERVER
          ? await api("extract", { text: input })
          : extractWithReview(input);
        for (let i = 0; result.job && i < 90; i++) {
          await new Promise((r) => setTimeout(r, 1200));
          result = await api("jobs/" + result.job);
        }
        if (!result.deal)
          throw Error("Extraction timed out. No data was saved.");
        preview([validate(result.deal)]);
        suggest(result.suggestions ?? []);
        setLive(result.source === "live");
        approve(false);
      } else {
        const rows = input
          .trim()
          .split(/\r?\n/)
          .filter((l) => l.trim() !== fields.join(","));
        if (!rows.length || rows.length > 100)
          throw Error("Provide 1–100 rows.");
        preview(
          rows.map((l) => {
            const [name, sector, ...a] = l.split(",").map((s) => s.trim());
            return validate({
              name,
              sector,
              revenue: +a[0],
              ebitda: +a[1],
              fcf: +a[2],
              growth: +a[3],
              ask: +a[4],
              note: a.slice(5).join(", "),
            });
          }),
        );
      }
    } catch (e) {
      warn(String(e));
    } finally {
      wait(false);
    }
  }
  const sliders: [keyof Params, string, number, number, number][] = [
    ["growth", "FCF growth", -20, 50, 0.5],
    ["wacc", "Discount rate", 8, 22, 0.5],
    ["terminal", "Terminal growth", 0, 4, 0.25],
    ["vol", "Growth volatility", 0, 25, 0.5],
  ];
  const x = (n: number) =>
    38 + Math.min(1, Math.max(0, (n - m.low) / (m.high - m.low || 1))) * 552;
  return (
    <>
      <header>
        <div className="wrap bar">
          <b className="brand">
            <Layers /> DealLens
          </b>
          <span className="tag">Investment screening</span>
          <div className="spacer" />
          <button onClick={() => show("Methodology")}>
            <BookOpen /> Methodology
          </button>
          <button className="primary" onClick={() => show("Import deals")}>
            <Plus /> Import deals
          </button>
        </div>
      </header>
      <main className="wrap">
        <div className="bar heading">
          <h1>Deal pipeline</h1>
          <span className="pill">{SERVER ? "Local API" : "Offline demo"}</span>
          <div className="spacer" />
          <small>
            USD millions ·{" "}
            {deals.length === seed.length
              ? "Synthetic companies"
              : "Sample + imported data"}
          </small>
        </div>
        {error && !modal && <p role="alert">{error}</p>}
        <div className="layout">
          <aside>
            <div className="filters">
              <div className="bar">
                <button
                  className={!only ? "active" : ""}
                  onClick={() => filter(false)}
                >
                  All deals ({deals.length})
                </button>
                <button
                  className={only ? "active" : ""}
                  onClick={() => filter(true)}
                >
                  <Bookmark /> Saved ({saved.length})
                </button>
              </div>
              <label className="search">
                <Search />
                <input
                  aria-label="Search deals"
                  placeholder="Company, sector or keyword"
                  value={query}
                  onChange={(e) => {
                    search(e.target.value);
                    match(null);
                  }}
                />
              </label>
              {SERVER && query && (
                <button
                  onClick={() =>
                    api("search", { text: query })
                      .then(match)
                      .catch((e) => warn(String(e)))
                  }
                >
                  Rank by note similarity
                </button>
              )}
            </div>
            <label className="sort">
              Sort by
              <select
                aria-label="Sort deals"
                value={hits ? "similarity" : order}
                onChange={(e) => {
                  match(null);
                  rank(e.target.value);
                }}
              >
                {hits && <option value="similarity">Note similarity</option>}
                <option value="default">Pipeline order</option>
                <option value="gap">Highest DCF gap</option>
                <option value="margin">Highest EBITDA margin</option>
                <option value="multiple">Lowest EV / EBITDA</option>
              </select>
            </label>
            <div className="list">
              {shown.map((a) => (
                <button
                  className={"row " + (a.name === d.name ? "chosen" : "")}
                  key={a.name}
                  onClick={() => pick(a.name)}
                >
                  <span className={"logo c" + (deals.indexOf(a) % 5)}>
                    {a.name
                      .split(" ")
                      .map((w) => w[0])
                      .join("")
                      .slice(0, 2)}
                  </span>
                  <span className="co">
                    {a.name}
                    <small>{a.sector}</small>
                  </span>
                  <span>
                    {money(a.ask)}
                    <small>
                      {!hits && ["gap", "margin"].includes(order)
                        ? order === "gap"
                          ? pct(score(a) * 100)
                          : (score(a) * 100).toFixed(1) + "%"
                        : (a.ask / a.ebitda).toFixed(1) + "×"}
                    </small>
                  </span>
                </button>
              ))}
              {!shown.length && (
                <p>No matches. The last selection stays open.</p>
              )}
            </div>
          </aside>
          <section>
            <article>
              <div className="bar">
                <div>
                  <small className="eyebrow">{d.sector}</small>
                  <h2>{d.name}</h2>
                </div>
                <div className="spacer" />
                <button
                  aria-label="Save company"
                  aria-pressed={saved.includes(d.name)}
                  onClick={toggle}
                >
                  <Bookmark
                    fill={saved.includes(d.name) ? "currentColor" : "none"}
                  />
                </button>
                <button onClick={memo}>
                  <Download /> Memo
                </button>
              </div>
              <div className="metrics">
                {[
                  ["Revenue", money(d.revenue)],
                  ["EBITDA", money(d.ebitda)],
                  [
                    "EBITDA margin",
                    ((100 * d.ebitda) / d.revenue).toFixed(1) + "%",
                  ],
                  ["Asking EV", money(d.ask)],
                ].map(([k, n]) => (
                  <div key={k}>
                    <small>{k}</small>
                    <strong>{n}</strong>
                  </div>
                ))}
              </div>
              <div className="note">
                <ArrowUpRight />
                {d.note}
              </div>
            </article>
            <article>
              <div className="tabs">
                {["Valuation", "Sensitivity", "Cash flows"].map((t, i) => (
                  <button
                    key={i}
                    className={i === tab ? "active" : ""}
                    onClick={() => select(i)}
                  >
                    {t}
                  </button>
                ))}
              </div>
              <div className="analysis">
                <div className="plot">
                  <div className="bar">
                    <span>
                      <small>Modeled enterprise value</small>
                      <strong>{money(v.ev)}</strong>
                    </span>
                    <b className={"pill " + (gap < 0 ? "red" : "")}>
                      {pct(gap)} vs ask
                    </b>
                  </div>
                  {tab === 0 ? (
                    <>
                      <h3>
                        <ChartNoAxesCombined /> Enterprise value distribution
                      </h3>
                      <svg
                        viewBox="0 0 620 230"
                        role="img"
                        aria-label="Simulated enterprise value distribution"
                      >
                        {[45, 95, 145, 195].map((y) => (
                          <path
                            key={y}
                            d={"M38 " + y + "h552"}
                            stroke="#d9e5e5"
                            strokeDasharray="5 5"
                          />
                        ))}
                        {m.bins.map((n, i) => {
                          const height = (n / Math.max(...m.bins)) * 145;
                          return (
                            <rect
                              key={i}
                              x={38 + i * 17.25}
                              y={195 - height}
                              width="15"
                              height={height}
                              rx="3"
                              fill={
                                m.low + ((i + 0.5) * (m.high - m.low)) / 32 <
                                d.ask
                                  ? "#a7c5ce"
                                  : "#008674"
                              }
                            >
                              <title>{n} paths</title>
                            </rect>
                          );
                        })}
                        <path
                          d={"M" + x(d.ask) + " 34V195"}
                          stroke="#ad5614"
                          strokeDasharray="5 4"
                          strokeWidth="2"
                        />
                        <text
                          x={Math.max(97, Math.min(520, x(d.ask)))}
                          y="24"
                          textAnchor="middle"
                          fill="#994207"
                        >
                          {d.ask < m.low ? "← " : ""}Ask {money(d.ask)}
                          {d.ask > m.high ? " →" : ""}
                        </text>
                        {[0, 0.5, 1].map((i) => (
                          <text
                            key={i}
                            x={38 + i * 552}
                            y="220"
                            textAnchor="middle"
                            fill="#566e77"
                          >
                            {money(m.low + i * (m.high - m.low))}
                          </text>
                        ))}
                      </svg>
                      <div className="stats">
                        {["P10", "Median", "P90"].map((a, i) => (
                          <div key={a}>
                            <small>{a}</small>
                            <b>{money([m.p10, m.p50, m.p90][i])}</b>
                          </div>
                        ))}
                      </div>
                      <p>
                        <b>{(m.above * 100).toFixed(1)}%</b> of 5,000 simulated
                        values exceed the asking price.
                      </p>
                    </>
                  ) : tab === 1 ? (
                    <>
                      <h3>EV by discount rate and terminal growth</h3>
                      <table>
                        <thead>
                          <tr>
                            <th>WACC ↓</th>
                            {[-1, -0.5, 0, 0.5, 1].map((i) => (
                              <th key={i}>{p.terminal + i}%</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {[-2, -1, 0, 1, 2].map((i) => (
                            <tr key={i}>
                              <th>{p.wacc + i}%</th>
                              {[-1, -0.5, 0, 0.5, 1].map((j) => {
                                const n = dcf(d.fcf, {
                                  ...p,
                                  wacc: p.wacc + i,
                                  terminal: p.terminal + j,
                                }).ev;
                                return (
                                  <td
                                    key={j}
                                    className={n >= d.ask ? "up" : "down"}
                                    style={{
                                      outline:
                                        i === 0 && j === 0
                                          ? "2px solid #15394b"
                                          : "",
                                    }}
                                  >
                                    {n.toFixed(1)}
                                  </td>
                                );
                              })}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      <p>
                        Green cells meet or exceed the ask. The outlined cell is
                        your base case.
                      </p>
                    </>
                  ) : (
                    <>
                      <h3>Starting free cash flow · {money(d.fcf)}</h3>
                      <table>
                        <thead>
                          <tr>
                            <th>Year</th>
                            <th>FCF</th>
                            <th>Present value</th>
                          </tr>
                        </thead>
                        <tbody>
                          {v.flows.map((n, i) => (
                            <tr key={i}>
                              <td>{i + 1}</td>
                              <td>{n.toFixed(2)}</td>
                              <td>{v.present[i].toFixed(2)}</td>
                            </tr>
                          ))}
                          <tr>
                            <th>Terminal</th>
                            <td>—</td>
                            <th>{v.tv.toFixed(2)}</th>
                          </tr>
                        </tbody>
                      </table>
                      <p>
                        Terminal value accounts for{" "}
                        {((100 * v.tv) / v.ev).toFixed(1)}% of modeled EV.
                      </p>
                    </>
                  )}
                </div>
                <div className="controls">
                  <div className="bar">
                    <b>Assumptions</b>
                    <div className="spacer" />
                    <button onClick={() => set(assumptions(d))}>
                      <RotateCcw /> Reset
                    </button>
                  </div>
                  {sliders.map(([k, title, min, max, step]) => (
                    <label key={k}>
                      {title}
                      <b>
                        {p[k]}
                        {k === "vol" ? " pp" : "%"}
                      </b>
                      <input
                        aria-label={title}
                        type="range"
                        min={min}
                        max={max}
                        step={step}
                        value={p[k]}
                        onChange={(e) => set({ ...p, [k]: +e.target.value })}
                      />
                    </label>
                  ))}
                </div>
              </div>
            </article>
          </section>
        </div>
        <footer>
          DealLens　 /　 Hunter Agnew　 ·　 Illustrative model only. Saved
          selections and assumptions last for this session.
        </footer>
      </main>
      {modal && (
        <dialog
          ref={(el) => {
            if (el && !el.open) el.showModal();
          }}
          onCancel={(event) => {
            if (busy) event.preventDefault();
            else show("");
          }}
        >
          <div className="bar">
            <h2>{modal}</h2>
            <div className="spacer" />
            <button disabled={busy} aria-label="Close" onClick={() => show("")}>
              <X />
            </button>
          </div>
          {modal === "Methodology" ? (
            <>
              <p>
                Forecast five annual unlevered cash flows using the selected
                growth rate. Discount them at WACC. Terminal value equals
                year-five cash flow × (1 + perpetual growth) ÷ (WACC − perpetual
                growth), discounted five years.
              </p>
              <p>
                Each path draws five independent normal growth rates with the
                selected mean and standard deviation in percentage points,
                floored at −90%. WACC and terminal growth stay fixed. The
                histogram groups the outer 0.5% of each tail into the end bins.
                Use the sensitivity table to test rate risk.
              </p>
              <p>
                The gap is modeled EV divided by asking EV minus one. This
                screen omits debt financing and equity returns. Model
                frequencies depend on assumptions and do not predict deal
                success.
              </p>
            </>
          ) : (
            <>
              {
                <button
                  onClick={() =>
                    show(
                      modal === "Import deals"
                        ? "Extract statement"
                        : "Import deals",
                    )
                  }
                  disabled={busy}
                >
                  {modal === "Import deals"
                    ? "Extract statement"
                    : "Return to CSV"}
                </button>
              }
              {modal === "Import deals" ? (
                <>
                  <p>
                    Paste one row per company. Use USD millions and percentage
                    points. Only notes may contain commas. No quoting.
                  </p>
                  <code>{fields.join(",")}</code>
                  <button
                    onClick={() => {
                      edit(sample);
                      resetReview();
                    }}
                  >
                    Load example
                  </button>
                  <input
                    aria-label="CSV file"
                    type="file"
                    accept=".csv"
                    onChange={async (e) => {
                      const file = e.target.files?.[0];
                      if (file) {
                        edit(await file.text());
                        resetReview();
                      }
                    }}
                  />
                </>
              ) : (
                <>
                  <p>
                    Paste a labeled summary in USD millions. Put company, sector
                    and units on separate lines. Include annual FCF growth as a
                    percentage and end with a note. Check all figures before
                    saving.
                  </p>
                  <button
                    onClick={() => {
                      edit(`Synthetic confidential information memorandum
Company: Aspen Devices
Sector: Healthcare
All financial figures are USD millions.
Revenue 42. EBITDA 9. Unlevered free cash flow 6. Assumed annual free cash flow growth 11%. Asking enterprise value 72.
Hospital supply contracts renew in June.`);
                      resetReview();
                      warn("");
                    }}
                    disabled={busy}
                  >
                    Load sample statement
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => {
                      resetReview();
                      edit(
                        "Company: Summit Tools\nSector: Industrial\nUSD millions\nRevenue 42. Annual EBITDA value 9. Unlevered FCF 6. FCF growth 11%. Asking EV 72.\nNote: Verify annual earnings against the source.",
                      );
                    }}
                  >
                    Try Qwen review
                  </button>
                  <small>
                    {SERVER
                      ? "Processed by the local Python service."
                      : "Runs entirely in your browser."}{" "}
                    No API key required.
                  </small>
                </>
              )}
              <textarea
                aria-label="Deal input"
                rows={modal === "Import deals" ? 4 : 9}
                value={input}
                disabled={busy}
                onChange={(e) => {
                  edit(e.target.value);
                  resetReview();
                }}
              />
              {review.map((r, i) => (
                <p key={i}>{fields.map((k) => k + " = " + r[k]).join(" · ")}</p>
              ))}
              {suggestions.length > 0 && review.length > 0 && (
                <section className="qreview">
                  <strong>
                    Qwen 3B · {live ? "Local inference" : "Saved predictions"}
                  </strong>
                  <p>
                    Check the period and financial meaning against the source.
                    Edit the statement to correct a match, or close to discard.
                  </p>
                  {suggestions.map(({ label, key }) => (
                    <p key={key}>
                      “{label}” →{" "}
                      {
                        {
                          revenue: "Revenue",
                          ebitda: "EBITDA",
                          fcf: "Unlevered FCF",
                          growth: "Annual FCF growth",
                          ask: "Asking EV",
                        }[key]
                      }{" "}
                      · {review[0][key]}
                      {key === "growth" ? "%" : "M USD"}
                    </p>
                  ))}
                  <label>
                    <input
                      type="checkbox"
                      disabled={busy}
                      checked={approved}
                      onChange={(e) => approve(e.target.checked)}
                    />{" "}
                    I verified all suggested matches and amounts
                  </label>
                </section>
              )}
              {error && <p role="alert">{error}</p>}
              <button
                className="primary"
                disabled={
                  busy || !input.trim() || (suggestions.length > 0 && !approved)
                }
                onClick={processInput}
              >
                {busy
                  ? "Processing…"
                  : review.length
                    ? "Add to pipeline"
                    : modal === "Import deals"
                      ? "Review rows"
                      : "Extract locally"}
              </button>
              <p>
                {SERVER
                  ? "Added deals persist on this server."
                  : "Imports stay in memory until you reload."}
              </p>
            </>
          )}
        </dialog>
      )}
    </>
  );
}
createRoot(document.getElementById("app")!).render(<App />);
