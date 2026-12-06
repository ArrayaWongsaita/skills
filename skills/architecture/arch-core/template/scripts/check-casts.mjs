// A cast (`value as Email`) in domain or application skips the smart constructor that checks the value.
// Value object files (*.vo.ts) are where a brand is applied, so they are the one place a cast is allowed.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

const CORE = /^src\/modules\/[^/]+\/(domain|application)\//;
const EXEMPT = /\.(vo|spec|contract)\.ts$/;
const CAST = /\bas\s+(?!const\b)[A-Z]/;
const IMPORT_OR_EXPORT_ALIAS = /^\s*(import\b|export\s*[*{])/;

const walk = (dir) => readdirSync(dir).flatMap((name) => {
  const path = join(dir, name);
  return statSync(path).isDirectory() ? walk(path) : [path];
});

const offenders = [];
for (const file of walk("src")) {
  if (!CORE.test(file) || EXEMPT.test(file)) continue;
  readFileSync(file, "utf8").split("\n").forEach((line, index) => {
    const code = line.replace(/(["'`])(?:\\.|(?!\1).)*\1/g, '""');
    if (CAST.test(code) && !IMPORT_OR_EXPORT_ALIAS.test(code)) {
      offenders.push(`${file}:${index + 1}  (a cast skips the check: use the value object's parse function)`);
    }
  });
}
if (offenders.length > 0) { console.error(offenders.join("\n")); process.exit(1); }
console.log("casts ok");
