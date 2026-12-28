// Builds the card and the pages into dist/assets.json. Each becomes one HTML file with nothing to download.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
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

// The review video lives on its own branch, so it stays out of the plugin. To change it, push a new file there and update both values.
const VIDEO = {
  url: "https://raw.githubusercontent.com/huytieu/COG-second-brain/df6f21067c0a7182e44bb2a8db548ca28208b151/demo.mp4",
  sha256: "8bd4f2cb95102b733ed7b3b79947626d8158188d61dd59aecf495ba092f0ad0b",
};
const video = new URL("demo.mp4", import.meta.url);
const videoHash = (bytes) => createHash("sha256").update(bytes).digest("hex");
if (!existsSync(video) || videoHash(readFileSync(video)) !== VIDEO.sha256) {
  const response = await fetch(VIDEO.url);
  if (!response.ok) throw new Error(`demo video: ${response.status}`);
  const bytes = Buffer.from(await response.arrayBuffer());
  if (videoHash(bytes) !== VIDEO.sha256) throw new Error("demo video: the hash does not match");
  writeFileSync(video, bytes);
}
