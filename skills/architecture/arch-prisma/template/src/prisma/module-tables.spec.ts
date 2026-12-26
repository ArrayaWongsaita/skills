import { execFile } from "node:child_process";
import { globSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, sep } from "node:path";
import { promisify } from "node:util";
import { expect, it } from "vitest";
import { runPrisma } from "./test-database";

type Model = { readonly relations?: Readonly<Record<string, { readonly to: { readonly model: string; readonly namespace: string } }>> };
type Contract = { readonly domain: { readonly namespaces: Readonly<Record<string, { readonly models?: Readonly<Record<string, Model>> }>> } };

const contract = JSON.parse(readFileSync("src/prisma/contract.json", "utf8")) as Contract;
const namespaces = Object.entries(contract.domain.namespaces)
  .map(([name, { models = {} }]) => ({ name, models: Object.entries(models) }))
  .filter(({ models }) => models.length > 0);

const namespaceOf = (moduleName: string) => moduleName.replaceAll("-", "_");
const linesOf = (file: string) => readFileSync(file, "utf8").split(/\r?\n/);
const codeFiles = (pattern: string) => globSync(pattern).map((file) => ({ file: file.split(sep).join("/"), code: readFileSync(file, "utf8") }));

it("finds contract.json and contract.d.ts as the .prisma files describe them", async () => {
  const folder = mkdtempSync(join(tmpdir(), "contract-"));
  try {
    await runPrisma(["contract", "emit", "--output-path", folder]);
    for (const file of ["contract.json", "contract.d.ts"]) {
      expect(linesOf(join("src/prisma", file)), "run: pnpm exec prisma contract emit").toEqual(linesOf(join(folder, file)));
    }
  } finally {
    rmSync(folder, { recursive: true });
  }
}, 60_000);

// Why: Prisma runs ops.json, and says nothing when migration.ts, which people read, was changed after it.
it("finds in the ops.json of the newest migration what its migration.ts says", async () => {
  const newest = globSync("migrations/app/*/migration.ts").toSorted().at(-1);
  if (newest === undefined) return;
  const { stdout } = await promisify(execFile)(process.execPath, [newest, "--dry-run"]);
  const said: unknown = JSON.parse(stdout.split("--- ops.json ---")[1] ?? "");
  expect(JSON.parse(readFileSync(join(dirname(newest), "ops.json"), "utf8")), `run: node ${newest}`).toEqual(said);
}, 60_000);

it("finds every table in the namespace of a module", () => {
  const modules = Object.keys(JSON.parse(readFileSync("src/modules/module-map.json", "utf8")) as object).map(namespaceOf);
  expect(namespaces.map(({ name }) => name).filter((name) => !modules.includes(name)), "a namespace has the name of a module, with _ for -").toEqual([]);
});

it("finds no relation to a table of another module", () => {
  const crossing = namespaces.flatMap(({ name, models }) =>
    models.flatMap(([model, { relations = {} }]) =>
      Object.values(relations)
        .filter(({ to }) => to.namespace !== name)
        .map(({ to }) => `${name}.${model} -> ${to.namespace}.${to.model}`)));
  expect(crossing, "keep the id in a plain column, and ask the other module through its public API").toEqual([]);
});

it("finds no query on the tables of another module", () => {
  const crossing = codeFiles("src/modules/*/infrastructure/prisma/**/*.ts").flatMap(({ file, code }) => {
    const own = namespaceOf(file.split("/")[2] ?? "");
    const others = namespaces.map(({ name }) => name).filter((name) => name !== own);
    return others.filter((name) => reads(code, name)).map((name) => `${file} -> ${name}`);
  });
  expect(crossing, "ask the other module through its public API").toEqual([]);
});

it("finds Prisma only in the adapters, in src/prisma/ and in a host", () => {
  const importsPrisma = /\b(from|import|require)\s*\(?\s*["'](@prisma\/|prisma\/|pg["'])/;
  const elsewhere = codeFiles("src/**/*.{ts,tsx}").filter(({ file, code }) => !/^src\/(prisma|hosts)\/|\/infrastructure\/prisma\//.test(file) && importsPrisma.test(code));
  expect(elsewhere.map(({ file }) => file), "pass plain data out of the adapter").toEqual([]);
});

/** Finds the tables of `name` in the ORM and the SQL builder, also when either has got another name, and in raw SQL. */
function reads(code: string, name: string): boolean {
  const withoutComments = code.replace(/\/\*[\s\S]*?\*\/|(^|\s)\/\/.*$/gm, "");
  const renamed = [...withoutComments.matchAll(/(\w+)\s*=\s*[\w.]*\b(?:orm|sql)\s*[;,\n]|\b(?:orm|sql)\s*:\s*(\w+)/g)].map(([, variable, field]) => variable ?? field);
  const tables = `\\b(?:${["orm", "sql", ...renamed].join("|")})\\b`;
  const rawSql = (withoutComments.match(/\bsql\s*`[^`]*`/g) ?? []).join("\n");
  return [
    `${tables}\\s*\\.\\s*${name}\\b`,
    `${tables}\\[["']${name}["']\\]`,
    `\\{[^{}]*\\b${name}\\b[^{}]*\\}\\s*=\\s*[\\w.]*${tables}(?!\\s*[.[])`,
    `${tables}\\s*:\\s*\\{[^{}]*\\b${name}\\b`,
    `"${name}"\\s*\\.\\s*"`,
    `\\b(?:from|join|into|update)\\s+${name}\\s*\\.\\s*"?\\w`,
  ].some((way) => new RegExp(way, "i").test(withoutComments)) || new RegExp(`\\b${name}"?\\s*\\.\\s*"?\\w`, "i").test(rawSql);
}
