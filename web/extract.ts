import cache from "./review.json" with { type: "json" };
import labels from "./labels.json" with { type: "json" };
import { type Deal, validate } from "./model.ts";

function grams(label: string) {
  const s = "  " + label + "  ";
  return new Set(
    Array.from({ length: s.length - 2 }, (_, i) => s.slice(i, i + 3)),
  );
}
export type Suggestion = { label: string; key: keyof typeof labels };
function classify(label: string, suggestions?: Suggestion[]) {
  if (
    cache.blocked.includes(label) ||
    /\b(levered|monthly|quarterly|gross|margin|debt|equity|prior|projected|forecast|multiple|normalized|percent|decline|ebitd|ebit|ebita|adjustments|after|before|excluding|including)\b/.test(
      label,
    )
  )
    throw Error("Unsupported financial basis");
  const tokens = grams(label);
  const scores = Object.entries(labels)
    .map(([key, names]) => ({
      key,
      score: Math.max(
        ...names.map((n) => {
          const ref = grams(n);
          return (
            (2 * [...tokens].filter((t) => ref.has(t)).length) /
            (tokens.size + ref.size)
          );
        }),
      ),
    }))
    .sort((a, b) => b.score - a.score);
  if (scores[0].score < 0.79 || scores[0].score - scores[1].score < 0.12) {
    const predictions: Record<string, string> = cache.predictions;
    const key = predictions[label] as keyof typeof labels;
    if (
      !suggestions ||
      !Object.hasOwn(predictions, label) ||
      !Object.hasOwn(labels, key)
    )
      throw Error("Unrecognized or ambiguous label: " + label);
    suggestions.push({ label, key });
    return key;
  }
  return scores[0].key;
}
export function extract(text: string, suggestions?: Suggestion[]) {
  if (text.length > 20000) throw Error("Maximum 20,000 characters.");
  const lines = text
    .split(/\r?\n/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (
    lines[0]?.toLowerCase() === "synthetic confidential information memorandum"
  )
    lines.shift();
  if (
    lines.length < 5 ||
    !/^company:/i.test(lines[0]) ||
    !/^sector:/i.test(lines[1]) ||
    !/^(all financial figures are )?usd millions\.?$/i.test(lines[2])
  )
    throw Error(
      "Use the example format with Company, Sector and USD millions.",
    );
  const note = lines.pop()!;
  if (!note.startsWith("Note:") && /\d/.test(note))
    throw Error("Prefix notes containing numbers with Note:");
  const result: Record<string, number> = {};
  for (const part of lines
    .slice(3)
    .join("\n")
    .split(/(?:\.(?!\d)|[;\n])+/)) {
    if (!part.trim()) continue;
    const m = part
      .trim()
      .match(/^([a-zA-Z ]{1,80}?)[ :=]+\$?(-?\d+(?:\.\d+)?)(%?)$/);
    if (!m) throw Error("Expected a labeled amount.");
    const key = classify(
      m[1].trim().toLowerCase().replace(/ +/g, " "),
      suggestions,
    );
    if (
      key in result ||
      (key === "growth") !== !!m[3] ||
      (key === "growth" && part.includes("$"))
    )
      throw Error("Duplicate field or invalid units.");
    result[key] = Number(m[2]);
  }
  return validate({
    name: lines[0].slice(8).trim(),
    sector: lines[1].slice(7).trim(),
    note: note.replace(/^Note:/, "").trim(),
    ...result,
  } as Deal);
}

export function extractWithReview(text: string) {
  const suggestions: Suggestion[] = [];
  return { deal: extract(text, suggestions), suggestions, source: "saved" };
}
