// Download the pinned Swagger UI browser assets once, so `npm run serve` can
// serve them locally without a CDN. Contracts never leave the machine.
import { access, mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const VERSION = "5.35.0";
const BASE = `https://cdn.jsdelivr.net/npm/swagger-ui-dist@${VERSION}/`;
const FILES = [
  "swagger-ui.css",
  "swagger-ui-bundle.js",
  "swagger-ui-standalone-preset.js",
];

const here = dirname(fileURLToPath(import.meta.url));
const vendor = join(here, "..", "vendor");
await mkdir(vendor, { recursive: true });

const force = process.argv.includes("--force");
for (const file of FILES) {
  const target = join(vendor, file);
  if (!force) {
    try {
      await access(target);
      continue;
    } catch {
      // Missing asset: download it below.
    }
  }
  const response = await fetch(BASE + file);
  if (!response.ok) {
    throw new Error(`No se pudo descargar ${file}: HTTP ${response.status}`);
  }
  await writeFile(target, Buffer.from(await response.arrayBuffer()));
  console.log(`Descargado ${file}`);
}
console.log(`Swagger UI ${VERSION} disponible en vendor/`);
