// Runs the handler on Node. Writes no request data to the log.
import { createServer } from "node:http";
import { createReadStream, readFileSync, statSync } from "node:fs";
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

// The review video for the OpenAI directory. build.mjs downloads it. Without the file, the address answers 404.
const video = new URL("../demo.mp4", import.meta.url);
const videoSize = statSync(video, { throwIfNoEntry: false })?.size;
console.log(videoSize ? `demo video ${videoSize} bytes` : "demo video missing");

function sendVideo(req, res) {
  const headers = { "content-type": "video/mp4", "accept-ranges": "bytes", "cache-control": "public, max-age=300", "x-content-type-options": "nosniff" };
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range ?? "");
  let start = 0;
  let end = videoSize - 1;
  if (range && (range[1] || range[2])) {
    if (range[1]) {
      start = Number(range[1]);
      if (range[2]) end = Math.min(end, Number(range[2]));
    } else start = Math.max(0, videoSize - Number(range[2]));
    if (start > end) return void res.writeHead(416, { "content-range": `bytes */${videoSize}` }).end();
    headers["content-range"] = `bytes ${start}-${end}/${videoSize}`;
  }
  res.writeHead(headers["content-range"] ? 206 : 200, { ...headers, "content-length": end - start + 1 });
  if (req.method === "HEAD") return void res.end();
  const file = createReadStream(video, { start, end });
  file.on("error", () => res.destroy());
  res.on("close", () => file.destroy());
  file.pipe(res);
}

const http = createServer(limits, async (req, res) => {
  try {
    if (!["GET", "HEAD", "POST"].includes(req.method)) return void res.writeHead(405, { connection: "close" }).end();
    if (!/^\/(?!\/)/.test(req.url)) return void res.writeHead(400, { connection: "close" }).end();
    if (videoSize && req.method !== "POST" && req.url.split("?")[0] === "/demo.mp4") return void sendVideo(req, res);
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
