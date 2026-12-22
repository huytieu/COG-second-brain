// Pure note logic, shared by the server, the card and the save page.

export const MAX_NOTE = 40_000; // characters of Markdown
const MAX_NAME = 100;
const encoder = new TextEncoder();

// Half an emoji breaks a link.
const wellFormed = (text) => text.replace(/[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/g, "\ufffd");

// Removes characters that Windows, iOS or Android refuse, or that break an Obsidian link.
const plainName = (raw) =>
  wellFormed(String(raw ?? ""))
    .normalize("NFC")
    .replace(/[\u0000-\u001f\u007f\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, " ")
    .replace(/[\\/:*?"<>|#^[\]]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

/** Cleans one file or folder name. Returns "" when nothing usable is left. */
export function cleanName(raw) {
  let name = plainName(raw).replace(/^[.\s]+/, "");
  // File systems count bytes, so accented text needs a byte limit too.
  let chars = [...name].slice(0, MAX_NAME);
  while (encoder.encode(chars.join("")).length > 200) chars.pop();
  name = chars.join("").replace(/[. ]+$/, "");
  return /^(con|prn|aux|nul|com\d|lpt\d)(\.|$)/i.test(name) ? `${name.replace(/\..*/, "")} note` : name;
}

/** Cleans a folder inside the vault. Throws when the folder points outside it. */
export function cleanFolder(raw) {
  const text = String(raw ?? "").trim().replace(/\\/g, "/");
  if (/^(\/|~|[a-z]:)/i.test(text)) throw new Error("Use a folder inside your notes, such as 04-projects/garden.");
  const parts = text.split("/").map(plainName).filter((p) => p && p !== ".");
  if (parts.some((p) => p.startsWith("."))) throw new Error("A folder name cannot start with a dot.");
  return parts.map(cleanName).filter(Boolean).join("/");
}

export function cleanTitle(raw) {
  return cleanName(String(raw ?? "").trim().replace(/\.md$/i, ""));
}

/** Splits and cleans the path of a note. Throws when it points outside the vault. */
export function cleanPath(raw) {
  const parts = String(raw ?? "").trim().replace(/\\/g, "/").split("/");
  const title = cleanTitle(parts.pop());
  if (!title) throw new Error("Which note should this go into? Give its name or path.");
  // One empty part means a leading slash, which cleanFolder refuses.
  return { title, folder: cleanFolder(parts.length === 1 && !parts[0] ? "/" : parts.join("/")) };
}

/** Obsidian tags hold letters, digits, emoji, _ - and /, and need one character that is not a digit. */
export function cleanTags(raw) {
  const list = Array.isArray(raw) ? raw : String(raw ?? "").split(",");
  const tags = list
    .map((t) =>
      String(t).normalize("NFC").trim().replace(/^#+/, "").replace(/\s+/g, "-")
        .replace(/[^\p{L}\p{M}\p{N}\p{Extended_Pictographic}\u{1f3fb}-\u{1f3ff}\u200d_/-]/gu, "").replace(/\/{2,}/g, "/").replace(/^\/|\/$/g, ""))
    .filter((t) => t && !/^[\d/]+$/.test(t));
  return [...new Set(tags)];
}

export const notePath = (folder, title) => `${folder ? `${folder}/` : ""}${title}.md`;

/** Properties that a note can hold: text, numbers, yes or no, empty, and lists of those. */
export const isProperty = (v) => {
  const simple = (x) => x === null || typeof x === "string" || typeof x === "boolean" || Number.isFinite(x);
  return simple(v) || (Array.isArray(v) && v.every(simple));
};

/** Removes blank lines around the text. Keeps the indent of the first line. */
export const trimLines = (text) => text.replace(/\r\n?/g, "\n").replace(/^(?:[ \t]*\n)+/, "").trimEnd();

/** The text as it is saved. A rule on the first line would be read as the start of properties. */
export const bodyText = (body) => {
  const text = `${trimLines(body)}\n`;
  return text.startsWith("---") ? `\n${text}` : text;
};

const PLAIN_KEY = /^(?!(?:true|false|null|yes|no|on|off|y|n)$)[a-z_][\w-]*$/i;

/** JSON values are valid YAML, so quoting is always right. */
export function noteText(properties, tags, body) {
  const all = { ...properties };
  delete all.tags;
  if (tags.length) all.tags = tags;
  const lines = Object.entries(all).map(([k, v]) => `${PLAIN_KEY.test(k) ? k : JSON.stringify(k)}: ${JSON.stringify(v)}`);
  return lines.length ? `---\n${lines.join("\n")}\n---\n\n${trimLines(body)}\n` : bodyText(body);
}

/** The block between --- lines at the top of a note, with or without a blank line before it. */
export const topBlock = (text) => /^---[ \t]*\n([\s\S]*?)\n---[ \t]*(?:\n|$)/.exec(text);

export const NO_FOLDER = "If this note is in a folder, add the folder. Without it, Obsidian can make a new note at the top of your notes.";

/** Things in the text that the user may not expect. */
export function bodyWarnings(body) {
  const text = trimLines(body);
  const warnings = topBlock(text) ? ["The block between --- lines at the top is saved as text, not as properties."] : [];
  let fence = null;
  for (const line of text.split("\n")) {
    const m = /^ {0,3}(`{3,}|~{3,})(.*)$/s.exec(line);
    if (!m) continue;
    if (!fence) {
      // Backticks later on the line make it inline code.
      if (m[1][0] === "~" || !m[2].includes("`")) fence = m[1];
    }
    else if (m[1][0] === fence[0] && m[1].length >= fence.length && !m[2].trim()) fence = null;
  }
  if (fence) warnings.push(`A code block is not closed. Add ${fence.length > 8 ? "its closing line" : fence} at the end of the code.`);
  return warnings;
}

// Handoff from the card to the save page. The data sits after the # in the link,
// so the browser never sends it to the server.
const toBase64 = (bytes) => {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};
const fromBase64 = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));

/** Reads a stream, and stops when it grows past the limit. */
export async function collect(stream, limit) {
  const reader = stream.getReader();
  const chunks = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > limit) {
      await reader.cancel();
      throw new Error("too large");
    }
    chunks.push(value);
  }
  return new Uint8Array(await new Blob(chunks).arrayBuffer());
}
const through = (bytes, transform, limit) => collect(new Blob([bytes]).stream().pipeThrough(transform), limit);

export async function encodeHandoff(note) {
  const bytes = encoder.encode(JSON.stringify(note));
  if (typeof CompressionStream === "undefined") return `0.${toBase64(bytes)}`;
  return `1.${toBase64(await through(bytes, new CompressionStream("deflate-raw"), Infinity))}`;
}

/** Decodes and checks a handoff. Anyone can write such a link, so nothing in it is trusted. */
export async function decodeHandoff(link) {
  const [, version, data] = /^([01])\.([\w-]+)$/.exec(link) ?? [];
  if (!version || data.length > 600_000) throw new Error("bad link");
  let bytes = fromBase64(data);
  if (version === "1") bytes = await through(bytes, new DecompressionStream("deflate-raw"), 400_000);
  const note = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  if (typeof note.text !== "string" || !note.text.trim()) throw new Error("bad note");
  const out = { mode: note.mode, text: wellFormed(note.text), vault: cleanName(note.vault) };
  if (note.mode === "daily") {
    out.heading = cleanHeading(note.heading);
    out.position = note.position === "prepend" ? "prepend" : "append";
    return out;
  }
  const { folder, title } = cleanPath(note.path);
  out.path = notePath(folder, title);
  if (note.mode === "add") {
    out.heading = cleanHeading(note.heading);
    out.position = note.position === "prepend" ? "prepend" : "append";
  } else if (note.mode !== "new") throw new Error("bad mode");
  return out;
}

export const cleanHeading = (raw) => wellFormed(String(raw ?? "")).replace(/^[#\s]+/, "").replace(/\s+/g, " ").trim().slice(0, 200);

/** Obsidian link. A long note goes by clipboard, because Windows cuts off long links. */
export function obsidianLink(note, useClipboard) {
  const q = [];
  const add = (k, v) => v && q.push(v === true ? k : `${k}=${encodeURIComponent(v)}`);
  add("vault", note.vault);
  add("file", note.mode === "daily" ? "" : note.path);
  if (note.mode !== "new") {
    add(note.position, "true");
    add("heading", note.heading);
  }
  if (useClipboard) add("clipboard", true);
  else add("content", note.text);
  return `obsidian://${note.mode === "daily" ? "daily" : "new"}?${q.join("&")}`;
}
