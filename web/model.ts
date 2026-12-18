export type Deal = {
  name: string;
  sector: string;
  revenue: number;
  ebitda: number;
  fcf: number;
  growth: number;
  ask: number;
  note: string;
};
export const fields = [
  "name",
  "sector",
  "revenue",
  "ebitda",
  "fcf",
  "growth",
  "ask",
  "note",
] as const;
export function validate(d: Deal) {
  if (
    d.name?.length > 140 ||
    d.sector?.length > 140 ||
    ![d.name, d.sector, d.note].every(
      (v) => typeof v === "string" && v.trim() && v.length <= 2000,
    ) ||
    ![d.revenue, d.ebitda, d.fcf, d.ask].every(
      (v) => Number.isFinite(v) && v >= 0.01 && v <= 1e6,
    ) ||
    d.ebitda > d.revenue ||
    d.fcf > d.ebitda ||
    !Number.isFinite(d.growth) ||
    d.growth < -20 ||
    d.growth > 50
  )
    throw Error(
      "Check the example format. Require 0.01 ≤ FCF ≤ EBITDA ≤ revenue, positive asking EV and growth from −20 to 50%.",
    );
  return d;
}
export const assumptions = (d: Deal) => ({
  growth: d.growth,
  wacc: 12,
  terminal: 2.5,
  vol: 5,
});
export type Params = ReturnType<typeof assumptions>;
export function dcf(fcf: number, { growth, wacc, terminal }: Params) {
  if (!(wacc > terminal && fcf > 0))
    throw Error("Discount rate must exceed perpetual growth.");
  const flows = Array.from(
    { length: 5 },
    (_, i) => fcf * (1 + growth / 100) ** (i + 1),
  );
  const present = flows.map((v, i) => v / (1 + wacc / 100) ** (i + 1));
  const tv =
    (flows[4] * (100 + terminal)) / (wacc - terminal) / (1 + wacc / 100) ** 5;
  return { flows, present, tv, ev: present.reduce((a, b) => a + b, tv) };
}
// Common random numbers make neighboring slider settings comparable.
export function simulate(d: Deal, p: Params, n = 5000) {
  let seed = 101;
  const u = () =>
    ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) + 0.5) / 4294967296;
  const paths = Array.from({ length: n }, () => {
    let cash = d.fcf,
      ev = 0,
      discount = 1;
    for (let year = 0; year < 5; year++) {
      const z = Math.sqrt(-2 * Math.log(u())) * Math.cos(2 * Math.PI * u());
      cash *= 1 + Math.max(-90, p.growth + p.vol * z) / 100;
      discount *= 1 + p.wacc / 100;
      ev += cash / discount;
    }
    return ev + (cash * (100 + p.terminal)) / (p.wacc - p.terminal) / discount;
  }).sort((a, b) => a - b);
  const q = (f: number) => paths[Math.floor((n - 1) * f)];
  const bins = Array(32).fill(0);
  const low = p.vol === 0 ? q(0.5) * 0.9 : q(0.005),
    high = p.vol === 0 ? q(0.5) * 1.1 : q(0.995);
  for (const x of paths)
    bins[
      Math.max(
        0,
        Math.min(31, Math.floor((32 * (x - low)) / (high - low || 1))),
      )
    ]++;
  return {
    bins,
    low,
    high,
    p10: q(0.1),
    p50: q(0.5),
    p90: q(0.9),
    above: paths.filter((v) => v > d.ask).length / n,
  };
}
