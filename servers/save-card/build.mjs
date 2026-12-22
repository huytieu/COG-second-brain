// Builds the card and the pages into dist/assets.json. Each becomes one HTML file with nothing to download.
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { build } from "esbuild";

const read = (name) => readFileSync(new URL(`src/${name}`, import.meta.url), "utf8");
const sha = (text) => createHash("sha256").update(text).digest("base64");
const theme = read("theme.css");

async function bundle(name) {
  const out = await build({
    entryPoints: [new URL(`src/${name}`, import.meta.url).pathname],
    bundle: true, minify: true, write: false, format: "iife", target: ["es2022", "safari16"], charset: "ascii",
  });
  return out.outputFiles[0].text.trim().replaceAll("</script", "<\\/script");
}

async function page(html, script) {
  let out = read(html).replace("/*theme*/", () => theme);
  if (out.includes("/*shot*/")) {
    const png = readFileSync(new URL("src/card.png", import.meta.url));
    // A PNG holds its height at byte 20.
    out = out.replace("/*shot*/", `data:image/png;base64,${png.toString("base64")}`).replace("/*height*/", png.readUInt32BE(20));
  }
  const js = script ? await bundle(script) : "";
  if (js) out = out.replace("/*script*/", () => js);
  const csp = `default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src ${js ? `'sha256-${sha(js)}'` : "'none'"}; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`;
  return { html: out, csp };
}

const card = (await page("card.html", "card.js")).html;
const pages = {
  "/save": await page("save.html", "save.js"),
  "/": await page("home.html"),
  "/privacy": await page("privacy.html"),
  "/terms": await page("terms.html"),
};
mkdirSync(new URL("dist/", import.meta.url), { recursive: true });
const hash = createHash("sha256").update(card).digest("hex").slice(0, 10);
writeFileSync(new URL("dist/assets.json", import.meta.url), JSON.stringify({ card: { html: card, hash }, pages }));
console.log(`card ${hash}, ${Math.round(card.length / 1024)} KB`);
