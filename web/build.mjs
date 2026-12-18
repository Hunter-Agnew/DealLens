import { createHash } from "node:crypto";
import { build } from "esbuild";
import { readFileSync, writeFileSync } from "node:fs";
const css = readFileSync("style.css", "utf8");
for (const api of [false, true]) {
  const js = (
    await build({
      entryPoints: ["app.tsx"],
      bundle: true,
      write: false,
      minify: true,
      legalComments: "inline",
      define: { SERVER: String(api) },
    })
  ).outputFiles[0].text;
  const safeJS = js.replaceAll("</script", "<\\/script");
  const hash = createHash("sha256").update(safeJS).digest("base64");
  const policy = `default-src 'none'; script-src 'sha256-${hash}'; style-src 'unsafe-inline'; connect-src ${api ? "'self'" : "'none'"}; base-uri 'none'; form-action 'none'`;
  writeFileSync(
    api ? "index.html" : "DealLens.html",
    '<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="' +
      policy +
      '"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DealLens • Investment screening</title><style>' +
      css +
      '</style><body><div id="app"></div><script>' +
      safeJS +
      "</script></body></html>",
  );
}
