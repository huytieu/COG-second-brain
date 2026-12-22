// The MCP server. Stateless: every request builds a fresh server, and nothing is stored or logged.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { WebStandardStreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js";
import { parseDocument, visit } from "yaml";
import { z } from "zod";
import { MAX_NOTE, NO_FOLDER, bodyText, bodyWarnings, cleanFolder, cleanHeading, cleanName, cleanPath, cleanTags, cleanTitle, collect, isProperty, notePath, noteText, topBlock, trimLines } from "./note.js";

export const VERSION = "0.1.0";

const INSTRUCTIONS = `Use these tools when the user wants to keep something from the chat as a Markdown note.
prepare_note makes a new note. prepare_note_addition adds text to today's daily note or to a note the user names.
Both only show a card. Nothing is saved until the user presses a button on it, so say the note is ready to save, never that it is saved.
If the card cannot be shown, give the user the text in the note field as a Markdown block.
These tools cannot read, search, change or delete the user's notes.
Call this plugin COG in replies. It is not an Obsidian product. Name the button on the card exactly: Save note, or Add to note.
Leave out passwords, access keys, payment numbers, government numbers and medical records.`;

const READ_ONLY = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };
const vault = z.string().max(200).optional().describe("Obsidian vault name. Only if the user named one.");
const markdown = z.string().max(MAX_NOTE).refine((s) => s.trim(), "The note has no text.");
const MAX_PROPERTIES = 4_000; // characters. A larger block is slow to read.
const value = z.union([z.string().max(2000), z.number(), z.boolean(), z.array(z.string().max(2000)).max(50)]);

/** Splits properties off the top of a note that already has them. Text that is not plainly properties stays in the note. */
function splitProperties(text) {
  const asText = { properties: {}, body: text };
  const m = topBlock(text);
  // A blank first line, or a # line, means a rule above ordinary text.
  if (!m || m[1].length > MAX_PROPERTIES || /^\s*(?:#|$)/m.test(m[1])) return asText;
  try {
    // The default level prints warnings with note text in them.
    const doc = parseDocument(m[1], { schema: "core", logLevel: "error", prettyErrors: false });
    let comments = false;
    visit(doc, {
      Node(_, node) {
        comments ||= Boolean(node.comment || node.commentBefore);
        // Keep values such as 1.10 or 02134 as they were written.
        if (typeof node.value === "number" && node.source !== undefined && String(node.value) !== node.source && Number.isFinite(node.value)) node.value = node.source;
      },
    });
    const data = doc.toJS({ maxAliasCount: 0 });
    if (doc.errors.length || comments || !data || typeof data !== "object" || Array.isArray(data) || !Object.values(data).every(isProperty)) return asText;
    return { properties: data, body: text.slice(m[0].length) };
  } catch {
    return asText; // An alias.
  }
}

const result = (origin, summary, visible, card) => ({
  content: [{ type: "text", text: `${summary} The card shows the text, so do not repeat it. If there is no card, give the user the note field as a Markdown block.` }],
  structuredContent: { status: "ready_to_save", ...visible },
  // Only the card reads this.
  _meta: { card: { ...card, saveUrl: `${origin}/save` } },
});
const vaultWarning = (name) =>
  name && cleanName(name) !== name.trim() ? ["The vault name was changed. Obsidian may not find it."] : [];
const refuse = (message) => ({ content: [{ type: "text", text: message }], isError: true });

const cardUri = (card) => `ui://cog/note-card-${card.hash}.html`;
const OLD_CARD = /^ui:\/\/cog\/note-card-[0-9a-f]{10}\.html$/;

function createServer(origin, card, asked) {
  const server = new McpServer({ name: "cog-notes", title: "COG Notes", version: VERSION }, { instructions: INSTRUCTIONS });
  const uri = cardUri(card);

  // A chat that opened before an update still asks for the old card address.
  const contentUri = OLD_CARD.test(asked) ? asked : uri;
  server.registerResource("note-card", uri, { mimeType: "text/html;profile=mcp-app", description: "Editable note card" }, async () => ({
    contents: [{
      uri: contentUri,
      mimeType: "text/html;profile=mcp-app",
      text: card.html,
      _meta: {
        ui: { prefersBorder: true, domain: origin, csp: { connectDomains: [], resourceDomains: [] } },
        "openai/widgetDescription": "Shows the note text for editing, with buttons to save or copy it. The title and folder can be edited too, except for the daily note. Do not repeat the note in your reply.",
        "openai/widgetCSP": { connect_domains: [], resource_domains: [], redirect_domains: [origin] },
      },
    }],
  }));

  const meta = (invoking, invoked) => ({
    ui: { resourceUri: uri },
    "openai/outputTemplate": uri,
    "openai/toolInvocation/invoking": invoking,
    "openai/toolInvocation/invoked": invoked,
  });
  const output = {
    path: z.string().describe("Where the note goes, inside the notes folder"),
    status: z.literal("ready_to_save"),
    note: z.string().describe("The finished Markdown, for a chat that cannot show the card"),
    warnings: z.array(z.string()),
  };

  server.registerTool("prepare_note", {
    title: "Prepare a note",
    description: "Use this when the user asks to save, keep or export something from the chat as a new Markdown or Obsidian note. Shows a card where the user edits the title, folder, tags and text, then saves it. This tool does not save the note itself.",
    inputSchema: {
      title: z.string().trim().min(1).max(200).describe("Note title, exactly as the user wrote it. The server turns it into a safe file name."),
      markdown: markdown.describe("The finished note in Markdown, without properties at the top"),
      folder: z.string().max(300).optional().describe("Folder inside the user's notes, exactly as the user wrote it, such as 04-projects/garden. Leave out if unknown."),
      tags: z.array(z.string().max(100)).max(20).optional().describe("A few tags, without #"),
      properties: z.record(z.string().min(1).max(60), value).optional().describe("Other note properties, such as type, date or source"),
      vault,
    },
    outputSchema: output,
    annotations: READ_ONLY,
    _meta: meta("Preparing the note", "Note ready to save"),
  }, async (input) => {
    const title = cleanTitle(input.title);
    if (!title) return refuse("The title has no characters that a file name can use. Give the note a title with letters or numbers.");
    let folder;
    try {
      folder = cleanFolder(input.folder);
    } catch (e) {
      return refuse(e.message);
    }
    const split = splitProperties(trimLines(input.markdown.replace(/^\ufeff/, "")));
    if (!split.body.trim()) return refuse("The note has no text under its properties. Add the note text.");
    const properties = { ...split.properties, ...input.properties };
    // The card gets the tags as written, so it can show the user what changes.
    const tags = [...new Set([properties.tags ?? [], input.tags ?? []].flat().flatMap((t) => String(t).split(",")).map((t) => t.trim().replace(/^#+/, "")).filter(Boolean))];
    delete properties.tags;
    const warnings = [...bodyWarnings(split.body), ...vaultWarning(input.vault)];
    if (folder !== (input.folder ?? "").trim().replace(/\\/g, "/").replace(/\/+$/, "")) warnings.push("The folder name was changed. Check that it is the right folder.");
    if (title !== input.title.trim()) warnings.push("The title was changed so it works as a file name on every device.");
    const path = notePath(folder, title);
    return result(
      origin,
      `The note is ready to save as ${path}. The user must press Save note on the card. It is not saved yet.`,
      { path, warnings, note: noteText(properties, cleanTags(tags), split.body) },
      { mode: "new", title, folder, tags, properties, body: trimLines(split.body), vault: cleanName(input.vault), warnings },
    );
  });

  server.registerTool("prepare_note_addition", {
    title: "Prepare text for an existing note",
    description: "Use this when the user asks to add something from the chat to today's daily note or to a note they already have. Shows a card where the user edits the text, then adds it. This tool does not change the note itself, and it cannot check that the note or heading exists.",
    inputSchema: {
      markdown: markdown.describe("Only the text to add, in Markdown"),
      target: z.enum(["daily", "existing"]).describe("daily for today's daily note, existing for a note the user named"),
      path: z.string().max(400).optional().describe("Path of the note inside the user's notes, with its folder if the user gave one. Required when target is existing."),
      heading: z.string().max(200).optional().describe("Add under this heading. Only if the user named one."),
      position: z.enum(["append", "prepend"]).default("append").describe("append adds at the end, prepend at the start"),
      vault,
    },
    outputSchema: output,
    annotations: READ_ONLY,
    _meta: meta("Preparing the text", "Text ready to add"),
  }, async (input) => {
    let title = "";
    let folder = "";
    if (input.target === "existing") {
      try {
        ({ title, folder } = cleanPath(input.path));
      } catch (e) {
        return refuse(e.message);
      }
    }
    const warnings = [...bodyWarnings(input.markdown), ...vaultWarning(input.vault)];
    const path = input.target === "daily" ? "Today's daily note" : notePath(folder, title);
    if (input.target === "existing" && path !== `${input.path.trim().replace(/\.md$/i, "")}.md`)
      warnings.push("The note path was changed so it works on every device. Check that it still names the right note.");
    if (input.target === "existing" && !folder) warnings.push(NO_FOLDER);
    return result(
      origin,
      `The text is ready to add to ${path}. The user must press Add to note on the card. It is not added yet.`,
      { path, warnings, note: bodyText(input.markdown) },
      { mode: input.target === "daily" ? "daily" : "add", title, folder, tags: [], properties: {}, body: trimLines(input.markdown), heading: cleanHeading(input.heading), position: input.position, vault: cleanName(input.vault), warnings },
    );
  });
  return server;
}

const PAGE_HEADERS = {
  "content-type": "text/html; charset=utf-8",
  "cache-control": "no-store",
  "referrer-policy": "no-referrer",
  "x-content-type-options": "nosniff",
  "x-frame-options": "DENY",
  "strict-transport-security": "max-age=31536000",
};
const MAX_BODY = 320 * 1024; // room for the longest note with every character escaped
const text = (status, message, headers = {}) =>
  new Response(message, { status, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store", ...headers } });

/**
 * Standard fetch handler, so it runs on Node, Railway or Cloudflare.
 * assets: { card: { html, hash }, pages: { [path]: { html, csp } } }
 * env: { PUBLIC_ORIGIN, OPENAI_CHALLENGE }
 */
export async function handle(request, env, assets) {
  const origin = env.PUBLIC_ORIGIN.replace(/\/+$/, "");
  const { pathname } = new URL(request.url);
  if (pathname === "/mcp") {
    if (request.method !== "POST") return text(405, "This address takes MCP requests by POST.\n", { allow: "POST" });
    let raw;
    try {
      raw = request.body ? await collect(request.body, MAX_BODY) : new Uint8Array();
    } catch {
      return text(413, "The request is too large.\n");
    }
    const invalid = (code, message) => Response.json({ jsonrpc: "2.0", id: null, error: { code, message } }, { status: 400 });
    let body;
    try {
      body = JSON.parse(new TextDecoder().decode(raw));
    } catch {
      return invalid(-32700, "Parse error");
    }
    // Current MCP has no batches, and one request could hold a hundred calls.
    if (!body || typeof body !== "object" || Array.isArray(body)) return invalid(-32600, "Send one message for each request");
    if (JSON.stringify(body.params?.arguments?.properties ?? "").length > 5 * MAX_PROPERTIES)
      return Response.json({ jsonrpc: "2.0", id: body.id ?? null, result: refuse("The properties are too long. Put long text in the note itself.") });
    const asked = body.method === "resources/read" ? String(body.params?.uri) : "";
    if (OLD_CARD.test(asked)) body.params.uri = cardUri(assets.card);
    const server = createServer(origin, assets.card, asked);
    const transport = new WebStandardStreamableHTTPServerTransport({ sessionIdGenerator: undefined, enableJsonResponse: true });
    await server.connect(transport);
    const response = await transport.handleRequest(request, { parsedBody: body });
    response.headers.set("cache-control", "no-store");
    return response;
  }
  if (request.method !== "GET" && request.method !== "HEAD") return text(405, "Not allowed.\n", { allow: "GET, HEAD" });
  if (pathname === "/health") return text(200, "ok\n");
  if (pathname === "/.well-known/openai-apps-challenge" && env.OPENAI_CHALLENGE) return text(200, env.OPENAI_CHALLENGE);
  const page = assets.pages[pathname];
  return page ? new Response(page.html, { headers: { ...PAGE_HEADERS, "content-security-policy": page.csp } }) : text(404, "Not found.\n");
}
