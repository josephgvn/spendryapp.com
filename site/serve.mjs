import http from "node:http";
import { readFile, stat } from "node:fs/promises";
import { join, extname, normalize } from "node:path";
const root = process.argv[2], port = Number(process.argv[3] || 8781);
const types = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".ico": "image/x-icon", ".json": "application/json", ".xml": "application/xml", ".txt": "text/plain", ".csv": "text/csv", ".mp4": "video/mp4" };
http.createServer(async (req, res) => {
  try {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    let f = normalize(join(root, p));
    if (!f.startsWith(root)) { res.writeHead(403); return res.end(); }
    let s = await stat(f).catch(() => null);
    if (s && s.isDirectory()) { f = join(f, "index.html"); s = await stat(f).catch(() => null); }
    if (!s) { const nf = await readFile(join(root, "404.html")).catch(() => ""); res.writeHead(404, { "content-type": types[".html"] }); return res.end(nf); }
    const body = await readFile(f);
    const head = { "content-type": types[extname(f)] || "application/octet-stream", "cache-control": "no-cache", "accept-ranges": "bytes" };
    // A part of a file when a part is asked for (a video cannot be moved about in without it), as the real host does.
    const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || "");
    if (range && (range[1] || range[2])) {
      const from = range[1] ? Number(range[1]) : Math.max(0, body.length - Number(range[2]));
      const to = range[1] && range[2] ? Math.min(Number(range[2]), body.length - 1) : body.length - 1;
      if (from > to || from >= body.length) { res.writeHead(416, { "content-range": `bytes */${body.length}` }); return res.end(); }
      res.writeHead(206, { ...head, "content-range": `bytes ${from}-${to}/${body.length}`, "content-length": to - from + 1 });
      return res.end(body.subarray(from, to + 1));
    }
    res.writeHead(200, { ...head, "content-length": body.length });
    res.end(body);
  } catch (e) { res.writeHead(500); res.end(String(e)); }
}).listen(port, "127.0.0.1");
