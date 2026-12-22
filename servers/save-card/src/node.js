// Runs the handler on Node. Writes no request data to the log.
import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { Readable } from "node:stream";
import { handle } from "./server.js";

const assets = JSON.parse(readFileSync(new URL("../dist/assets.json", import.meta.url)));
const port = Number(process.env.PORT ?? 8788);
const env = {
  PUBLIC_ORIGIN: process.env.PUBLIC_ORIGIN ?? `http://localhost:${port}`,
  OPENAI_CHALLENGE: process.env.OPENAI_CHALLENGE,
};

// Node uses the longer of two timeouts for a stalled body, so both are set.
const limits = { headersTimeout: 10_000, requestTimeout: 15_000, connectionsCheckingInterval: 5_000 };
const http = createServer(limits, async (req, res) => {
  try {
    if (!["GET", "HEAD", "POST"].includes(req.method)) return void res.writeHead(405, { connection: "close" }).end();
    if (!/^\/(?!\/)/.test(req.url)) return void res.writeHead(400, { connection: "close" }).end();
    const post = req.method === "POST";
    const request = new Request(new URL(req.url, env.PUBLIC_ORIGIN), {
      method: req.method,
      headers: req.headers,
      ...(post && { body: Readable.toWeb(req), duplex: "half" }),
    });
    const response = await handle(request, env, assets);
    // Close when the body was not read to the end.
    res.writeHead(response.status, { ...Object.fromEntries(response.headers), ...(!req.complete && { connection: "close" }) });
    res.end(req.method === "HEAD" ? undefined : Buffer.from(await response.arrayBuffer()));
  } catch (error) {
    // The error name only: a message can hold note text.
    console.error("request failed:", error?.name);
    if (!res.headersSent) res.writeHead(500);
    res.end();
  }
});
http.maxConnections = 500;
http.listen(port, () => console.log(`cog-save-card on port ${port}`));
