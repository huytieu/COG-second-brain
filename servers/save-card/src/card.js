// The card inside the chat. Speaks the MCP Apps protocol, with ChatGPT's own API where it adds something.
import { MAX_NOTE, bodyWarnings, cleanFolder, cleanTags, cleanTitle, encodeHandoff, noteText, notePath, trimLines } from "./note.js";
import { copyText } from "./copy.js";

const $ = (id) => document.getElementById(id);
const pending = new Map();
let nextId = 1;
let card = null;
let saveUrl = "";

const post = (message) => parent.postMessage({ jsonrpc: "2.0", ...message }, "*");
const request = (method, params) =>
  new Promise((resolve, reject) => {
    pending.set(nextId, { resolve, reject });
    post({ id: nextId++, method, params });
  });

addEventListener("message", ({ source, data }) => {
  if (source !== parent || data?.jsonrpc !== "2.0") return;
  if (data.method === "ui/notifications/tool-result") show(data.params);
  else if (data.method === "ui/notifications/host-context-changed") theme(data.params?.theme);
  else if (data.method && data.id !== undefined) {
    const known = data.method === "ping" || data.method === "ui/resource-teardown";
    post(known ? { id: data.id, result: {} } : { id: data.id, error: { code: -32601, message: "Method not found" } });
  } else if (pending.has(data.id)) {
    const { resolve, reject } = pending.get(data.id);
    pending.delete(data.id);
    data.error ? reject(new Error(data.error.message)) : resolve(data.result);
  }
});

function theme(name) {
  if (name === "dark" || name === "light") document.documentElement.dataset.theme = name;
}

function say(message, isWarning) {
  $("status").textContent = message;
  $("status").className = `small ${isWarning ? "warn" : "muted"}`;
  $("status").hidden = !message;
}

function show(result) {
  const data = result?._meta?.card;
  if (!data) {
    if (result?.isError) $("wait").textContent = "This note could not be prepared. The reply in the chat says why.";
    return;
  }
  if (card) return; // Keep the user's edits when the host sends the result again.
  card = data;
  saveUrl = data.saveUrl;
  const isNew = card.mode === "new";
  $("title").value = card.title;
  $("folder").value = card.folder;
  $("tags").value = card.tags.join(", ");
  $("body").value = card.body;
  $("fields").hidden = !isNew;
  $("body").classList.toggle("short", !isNew);
  $("bodylabel").textContent = isNew ? "Text" : "Text to add";
  $("save").textContent = isNew ? "Save note" : "Add to note";
  const names = Object.keys(card.properties);
  $("props").hidden = !names.length;
  $("props").textContent = `Also saved at the top: ${names.map((k) => `${k} ${[card.properties[k]].flat().join(", ")}`).join(" · ")}`;
  $("vault").textContent = `In the vault ${card.vault}`;
  $("vault").hidden = !card.vault;
  $("wait").hidden = true;
  $("form").hidden = false;
  update();
}

/** Reads the fields. Returns the note, or the field that stops it. */
function read() {
  const body = $("body").value;
  if (!body.trim()) return { field: "body", error: "Write some text first." };
  if (body.length > MAX_NOTE) return { field: "body", error: `The text is too long. Keep it under ${MAX_NOTE.toLocaleString("en")} characters.` };
  if (card.mode !== "new") {
    const { mode, heading, position, vault } = card;
    return { note: { mode, heading, position, vault, path: mode === "add" ? notePath(card.folder, card.title) : undefined, text: trimLines(body) + "\n" } };
  }
  const title = cleanTitle($("title").value);
  if (!title) return { field: "title", error: "Give the note a title with letters or numbers." };
  try {
    const path = notePath(cleanFolder($("folder").value), title);
    return { note: { mode: "new", path, vault: card.vault, text: noteText(card.properties, cleanTags($("tags").value), body) } };
  } catch (e) {
    return { field: "folder", error: e.message };
  }
}

function update() {
  const { note, error } = read();
  if (card.mode === "new") {
    $("where").textContent = "Location";
    $("path").textContent = note ? note.path : error;
  } else {
    const place = card.position === "prepend" ? "start" : "end";
    $("where").textContent = card.heading ? `Added at the ${place} of “${card.heading}” in` : `Added at the ${place} of`;
    $("path").textContent = card.mode === "daily" ? "Today's daily note" : notePath(card.folder, card.title);
  }
  // Warnings about the text follow the edits. The others stay.
  const now = bodyWarnings($("body").value);
  const fixed = bodyWarnings(card.body);
  const list = [...now, ...card.warnings.filter((w) => !fixed.includes(w))];
  if (card.mode === "new") {
    const typed = $("tags").value.split(",").map((t) => t.trim()).filter(Boolean);
    const kept = cleanTags(typed);
    if (typed.join() !== kept.join()) list.push(kept.length ? `Tags will be saved as ${kept.join(", ")}.` : "These tags cannot be used. Add a letter to each one.");
  }
  $("warnings").replaceChildren(...list.map((w) => Object.assign(document.createElement("li"), { textContent: w })));
  $("warnings").hidden = !list.length;
}

function ready() {
  const { note, field, error } = read();
  if (note) return note;
  say(error, true);
  $(field).focus();
}

$("form").addEventListener("input", () => {
  say("");
  $("fulllabel").hidden = true;
  update();
});

// A plain button: a sandboxed frame can block form submission.
$("save").addEventListener("click", async () => {
  const note = ready();
  if (!note) return;
  const url = `${saveUrl}#${await encodeHandoff(note)}`;
  try {
    if (window.openai?.openExternal) await window.openai.openExternal({ href: url, redirectUrl: false });
    else if ((await request("ui/open-link", { url }))?.isError) throw new Error("refused");
    say(note.mode === "new" ? "Finish on the page that opened." : "Finish on the page that opened. Saving twice adds the text twice.");
  } catch {
    say("The save page did not open. Use Copy text and paste it into your notes.", true);
  }
});

$("copy").addEventListener("click", async () => {
  const note = ready();
  if (!note) return;
  if (await copyText(note.text)) return say("Copied.");
  $("fulllabel").hidden = false;
  $("full").value = note.text;
  $("full").focus();
  $("full").select();
  say("This app blocks the copy button. The text is selected, so copy it from the menu or keyboard.", true);
});

const size = new ResizeObserver(() => {
  post({ method: "ui/notifications/size-changed", params: { height: Math.ceil(document.documentElement.getBoundingClientRect().height) } });
});

theme(window.openai?.theme ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
request("ui/initialize", {
  appInfo: { name: "cog-note-card", version: "0.1.0" },
  appCapabilities: {},
  protocolVersion: "2026-01-26",
}).then((r) => {
  theme(r?.hostContext?.theme);
  post({ method: "ui/notifications/initialized", params: {} });
  size.observe(document.documentElement);
}, () => {});
