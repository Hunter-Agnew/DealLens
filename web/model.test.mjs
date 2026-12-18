import { test } from "node:test";
import assert from "node:assert/strict";
import { dcf, simulate, validate, assumptions } from "./model.ts";
import cases from "./deals.json" with { type: "json" };
const d = cases[0],
  p = assumptions(d);
test("constant growth equals one-stage perpetuity", () => {
  assert.ok(
    Math.abs(dcf(10, { ...p, growth: 2, terminal: 2 }).ev - 102) < 1e-8,
  );
});
test("invalid perpetual spread and inconsistent financials rejected", () => {
  assert.throws(() => dcf(1, { ...p, wacc: 2.5 }));
  assert.throws(() => validate({ ...d, fcf: d.revenue + 1 }));
  assert.throws(() => validate({ ...d, ask: NaN }));
});
test("all companies satisfy rate and simulation invariants", () => {
  for (const row of cases) {
    validate(row);
    const base = dcf(row.fcf, p).ev;
    assert.ok(dcf(row.fcf, { ...p, wacc: 13 }).ev < base);
    assert.ok(Math.abs(simulate(row, { ...p, vol: 0 }).p50 - base) < 1e-8);
    const sim = simulate(row, p);
    assert.equal(
      sim.bins.reduce((x, y) => x + y),
      5000,
    );
    assert.ok(sim.p10 < sim.p50 && sim.p50 < sim.p90);
    assert.deepEqual(sim, simulate(row, p));
  }
});
