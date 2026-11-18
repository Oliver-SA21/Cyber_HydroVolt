// Minimal local static server (no runtime dependencies) for the API viewers.
// It exposes only docs/08_api/ and binds to loopback by default.
import { createServer } from "node:http";
import { stat, readFile } from "node:fs/promises";
import { extname, join, normalize, resolve, sep } from "node:path";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

const project = dirname(fileURLToPath(import.meta.url));
const docsRoot = resolve(project, ".."); // docs/08_api
const port = Number(process.env.PORT || 8080);
const host = process.env.HOST || "127.0.0.1";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".yaml": "application/yaml; charset=utf-8",
  ".yml": "application/yaml; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".map": "application/json; charset=utf-8",
};

function safePath(urlPath) {
  const decoded = decodeURIComponent(urlPath.split("?")[0]);
  const normalized = normalize(decoded).replace(/^([/\\])+/, "");
  const absolute = resolve(docsRoot, normalized);
  if (absolute !== docsRoot && !absolute.startsWith(docsRoot + sep)) return null;
  return absolute;
}

const server = createServer(async (request, response) => {
  try {
    const url = new URL(request.url ?? "/", `http://${request.headers.host}`);
    if (url.pathname === "/") {
      response.writeHead(302, { Location: "/docs/08_api/local-viewer/" });
      response.end();
      return;
    }
    if (!url.pathname.startsWith("/docs/08_api/")) {
      response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("Ruta no disponible en el visor local.");
      return;
    }
    const relative = url.pathname.replace(/^\/docs\/08_api\/?/, "");
    let filePath = safePath(relative);
    if (!filePath) {
      response.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("Ruta no permitida.");
      return;
    }
    let info = await stat(filePath);
    if (info.isDirectory()) {
      if (!url.pathname.endsWith("/")) {
        response.writeHead(301, { Location: `${url.pathname}/` });
        response.end();
        return;
      }
      filePath = join(filePath, "index.html");
      info = await stat(filePath);
    }
    const contentType = MIME[extname(filePath).toLowerCase()] ?? "application/octet-stream";
    const body = await readFile(filePath);
    response.writeHead(200, {
      "Content-Type": contentType,
      "Content-Length": body.length,
      "Cache-Control": "no-store",
    });
    response.end(body);
  } catch (error) {
    const status = error && error.code === "ENOENT" ? 404 : 500;
    response.writeHead(status, { "Content-Type": "text/plain; charset=utf-8" });
    response.end(status === 404 ? "Archivo no encontrado." : "Error del visor local.");
  }
});

server.listen(port, host, () => {
  console.log(`Visor local en http://${host}:${port}/docs/08_api/local-viewer/`);
  console.log(`AsyncAPI en http://${host}:${port}/docs/08_api/asyncapi-site/`);
});
