// Copies the pipeline's output into public/data. Falls back to the bundled sample (fictional companies).
import { copyFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const real = join(here, "../../data");
const sample = join(here, "../sample");
const dest = join(here, "../public/data");
mkdirSync(dest, { recursive: true });
const src = existsSync(join(real, "latest.json")) && process.env.USE_SAMPLE !== "1" ? real : sample;
for (const f of ["latest.json", "history.json"]) {
  if (existsSync(join(src, f))) copyFileSync(join(src, f), join(dest, f));
}
console.log(`data: using ${src === real ? "pipeline output" : "SAMPLE data"}`);
