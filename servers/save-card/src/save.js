// The page the card opens. Reads the note from the part of the link after #, which browsers never send.
import { decodeHandoff, obsidianLink } from "./note.js";
import { copyText } from "./copy.js";

const $ = (id) => document.getElementById(id);
const LONG_LINK = 8_000;
let note;

const say = (message, isWarning) => {
  $("status").textContent = message;
  $("status").className = isWarning ? "warn" : "";
  $("status").hidden = false;
};

async function load() {
  const data = location.hash.slice(1);
  try {
    note = await decodeHandoff(data);
  } catch {
    $("problem").hidden = false;
    return;
  }
  // Takes the note out of the address bar. The browser history can still hold the first address.
  history.replaceState(null, "", location.pathname);
  if (note.mode !== "new") {
    const place = note.position === "prepend" ? "start" : "end";
    $("heading").textContent = "Add to note";
    $("where").textContent = note.heading ? `Added at the ${place} of “${note.heading}” in` : `Added at the ${place} of`;
  }
  $("path").textContent = note.path ?? "Today's daily note";
  $("vault").textContent = `In the vault ${note.vault}`;
  $("vault").hidden = !note.vault;
  $("text").textContent = note.text;
  $("ready").hidden = false;
}

$("obsidian").addEventListener("click", async () => {
  let link = obsidianLink(note, false);
  if (link.length > LONG_LINK) {
    if (!(await copyText(note.text))) return say("This note is too long to open directly, and the browser blocked copying. Use Download file.", true);
    link = obsidianLink(note, true);
  }
  location.href = link;
  $("obsidian").textContent = "Open again";
  say(note.mode === "new"
    ? "Check Obsidian for the note. If nothing opened, use Download file or Copy text."
    : "Check Obsidian for the text. Opening again adds it a second time.");
});

$("download").addEventListener("click", () => {
  // An addition never gets the name of the real note, so it cannot replace it.
  const file = (note.path ?? "Daily note.md").split("/").pop();
  const name = note.mode === "new" ? file : file.replace(/\.md$/, " addition.md");
  const url = URL.createObjectURL(new Blob([note.text], { type: "text/markdown;charset=utf-8" }));
  const link = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
  say(`Downloading ${name}`);
});

$("copy").addEventListener("click", async () => {
  if (await copyText(note.text)) return say("Copied.");
  getSelection().selectAllChildren($("text"));
  say("The browser blocked copying. The text is selected, so copy it from the menu or keyboard.", true);
});

document.documentElement.dataset.theme = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
addEventListener("hashchange", () => location.hash.length > 1 && location.reload());
load();
