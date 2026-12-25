import { execFileSync } from "node:child_process";
import { globSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, sep } from "node:path";
import { expect, it } from "vitest";

type Model = { readonly relations?: Readonly<Record<string, { readonly to: { readonly model: string; readonly namespace: string } }>> };
type Contract = { readonly domain: { readonly namespaces: Readonly<Record<string, { readonly models?: Readonly<Record<string, Model>> }>> } };

const contract = JSON.parse(readFileSync("src/prisma/contract.json", "utf8")) as Contract;
const namespaces = Object.entries(contract.domain.namespaces)
  .map(([name, { models = {} }]) => ({ name, models: Object.entries(models) }))
  .filter(({ models }) => models.length > 0);

const namespaceOf = (moduleName: string) => moduleName.replaceAll("-", "_");
const codeFiles = (pattern: string) => globSync(pattern).map((file) => ({ file: file.split(sep).join("/"), code: readFileSync(file, "utf8") }));

it("finds contract.json and contract.d.ts as the .prisma files describe them", () => {
  const folder = mkdtempSync(join(tmpdir(), "contract-"));
  try {
    execFileSync("pnpm", ["exec", "prisma", "contract", "emit", "--output-path", folder], { stdio: "pipe" });
    const emitted = JSON.parse(readFileSync(join(folder, "contract.json"), "utf8")) as Contract;
    expect(contract, "run: pnpm exec prisma contract emit").toEqual(emitted);
  } finally {
    rmSync(folder, { recursive: true });
  }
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
  const importsPrisma = /from "(@prisma\/|prisma\/|pg")/;
  const elsewhere = codeFiles("src/**/*.{ts,tsx}").filter(({ file, code }) => !/^src\/(prisma|hosts)\/|\/infrastructure\/prisma\//.test(file) && importsPrisma.test(code));
  expect(elsewhere.map(({ file }) => file), "pass plain data out of the adapter").toEqual([]);
});

/** `orm.name`, `const { … } = sql.name`, and in raw SQL `"name"."Table"` or `from name.table`. */
function reads(code: string, name: string): boolean {
  return new RegExp(`\\b(orm|sql)\\s*\\.\\s*${name}\\b|\\b(orm|sql)\\["${name}"\\]|"${name}"\\s*\\.|\\b(from|join|into|update)\\s+${name}\\s*\\.`, "i").test(code);
}
