// Each folder holds exactly one kind of file, and every file name ends with that kind.
// Fails with a list of offenders. A folder not listed here is also an offender.
import { readdirSync, statSync } from "node:fs";
import { join, relative, dirname } from "node:path";

const MODULE = "src/modules/[^/]+";
const FOLDERS = [
  [`${MODULE}/domain/entities`, "entity"],
  [`${MODULE}/domain/value-objects`, "vo"],
  [`${MODULE}/domain/rules`, "rule"],
  [`${MODULE}/domain/rejections`, "rejection"],
  [`${MODULE}/domain/events`, "event"],
  [`${MODULE}/domain/repositories`, "repository"],
  [`${MODULE}/application/use-cases`, "use-case"],
  [`${MODULE}/application/commands`, "command"],
  [`${MODULE}/application/queries`, "query"],
  [`${MODULE}/application/ports`, "port"],
  [`${MODULE}/infrastructure/repositories`, "repository"],
  [`${MODULE}/infrastructure/mappers`, "mapper"],
  [`${MODULE}/infrastructure/adapters`, "adapter"],
  [`${MODULE}/infrastructure/fakes`, "fake"],
  [`${MODULE}/presentation/http/requests`, "request"],
  [`${MODULE}/presentation/http/responses`, "response"],
  [`${MODULE}/presentation/http/mappers`, "mapper"],
  [`${MODULE}/presentation/express/routers`, "router"],
  [`${MODULE}/presentation/nest/controllers`, "controller"],
  [`${MODULE}/presentation/nest/modules`, "nest-module"],
  [`${MODULE}/presentation/cli/runners`, "cli"],
  [`${MODULE}/composition`, "composition"],
  [`${MODULE}`, "public-api"],
  ["src/shared/predicates", "predicate"],
  ["src/shared/results", "type"],
  ["src/shared/events", "type"],
  ["src/shared/value-objects", "vo"],
  ["src/shared/ports", "port"],
  ["src/shared/adapters", "adapter"],
  ["src/shared/fakes", "fake"],
  ["src/hosts/[^/]+", "host"],
];

const walk = (dir) => readdirSync(dir).flatMap((name) => {
  const path = join(dir, name);
  return statSync(path).isDirectory() ? walk(path) : [path];
});

const offenders = [];
for (const file of walk("src")) {
  const folder = dirname(file);
  const rule = FOLDERS.find(([pattern]) => new RegExp(`^${pattern}$`).test(folder));
  if (!rule) { offenders.push(`${file}  (no folder rule: put it in a folder that names its kind)`); continue; }
  const [, kind] = rule;
  if (!new RegExp(`\\.${kind}(\\.spec|\\.contract)?\\.ts$`).test(file)) {
    offenders.push(`${relative(".", file)}  (${relative(".", folder)}/ holds only *.${kind}.ts)`);
  }
}
if (offenders.length > 0) { console.error(offenders.join("\n")); process.exit(1); }
console.log("file names ok");
