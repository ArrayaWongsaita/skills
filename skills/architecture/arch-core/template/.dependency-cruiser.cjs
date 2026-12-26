// Who may import whom. The comment of a rule says what to do instead.
const { basename } = require("node:path");
const architecture = require("./scripts/architecture.cjs");

const OWN = "^src/modules/$1";
const FROM = "^src/modules/([^/]+)";
const TESTS = "\\.(spec|examples)\\.tsx?$";
const TESTS_OF_A_DOOR = "\\.public-api\\.spec\\.ts$";
const PLAIN_SHARED = "^src/shared/(words|result|identifier|[^/]+\\.value)\\.ts$";
const TOGETHER_AND_JOBS = "^src/shared/(together|jobs)\\.ts$";
const SHARED_PORTS = "^src/shared/[^/]+\\.ports\\.ts$";

const forbid = (name, comment, from, to) => ({ name, comment, severity: "error", from, to });
const outsideTests = (path) => ({ path, pathNot: TESTS });
const outsideTestsOfADoor = (path) => ({ path, pathNot: TESTS_OF_A_DOOR });

const coreRules = [
  forbid("domain-knows-only-domain", "Pass what the rule needs as an argument. The use case gets it from a port.",
    outsideTests(`${FROM}/domain/`), { pathNot: [`${OWN}/domain/`, PLAIN_SHARED, SHARED_PORTS] }),
  forbid("values-know-no-entity", "Give the value only what it needs, or move this to a rule.",
    { path: "\\.value\\.ts$" }, { path: "\\.entity\\.ts$" }),
  forbid("application-knows-only-domain-and-ports", "Describe what the use case needs in <module>.ports.ts. An adapter in infrastructure/ provides it.",
    outsideTests(`${FROM}/application/`), { pathNot: [`${OWN}/(application|domain)/`, PLAIN_SHARED, SHARED_PORTS, TOGETHER_AND_JOBS] }),
  forbid("use-cases-do-not-call-each-other", "What both do with a stored thing is a .step. A decision that both need is a .rule in domain/.",
    { path: "\\.(use-case|step)\\.ts$" }, { path: "\\.use-case\\.ts$", dependencyTypesNot: ["type-only"] }),
  forbid("public-api-shows-only-the-application", "Show a view from application/ instead of a domain type.",
    outsideTests(`${FROM}/[^/]+\\.public-api\\.ts$`), { pathNot: [`${OWN}/application/`, PLAIN_SHARED] }),
];

const moduleRules = [
  forbid("presentation-enters-by-the-public-api", "Call the module through <module>.public-api.ts. A host passes the module in.",
    outsideTests(`${FROM}/presentation/`), { path: "^src/", pathNot: [`${OWN}/(presentation/|[^/]+\\.public-api\\.ts$)`, "^src/shared/"] }),
  forbid("infrastructure-ignores-presentation", "Move what both need to application/ or src/shared/.",
    { path: `${FROM}/infrastructure/` }, { path: `${OWN}/presentation/` }),
  forbid("only-infrastructure-calls-other-modules", "Declare a port in application/, and call the other module in infrastructure/<other module>/.",
    { path: `${FROM}/`, pathNot: ["^src/modules/[^/]+/infrastructure/", TESTS_OF_A_DOOR] }, { path: "^src/modules/[^/]+/", pathNot: `${OWN}/` }),
  forbid("other-modules-only-through-the-public-api", "Import from the <module>.public-api.ts of the other module.",
    outsideTestsOfADoor(`${FROM}/`), { path: "^src/modules/[^/]+/", pathNot: [`${OWN}/`, "\\.public-api\\.ts$"] }),
  forbid("other-modules-by-type-only", "Write import type. A host builds the other module and passes it in.",
    outsideTestsOfADoor(`${FROM}/`), { path: "^src/modules/[^/]+/", pathNot: `${OWN}/`, dependencyTypesNot: ["type-only"] }),
  forbid("tests-build-other-modules-as-a-host-does", "Build the other module with its create<Module>(...) and its own adapters.",
    { path: `${FROM}/[^/]+${TESTS_OF_A_DOOR}` }, { path: "^src/modules/[^/]+/(domain|application|presentation)/", pathNot: `${OWN}/` }),
  ...Object.entries(architecture.moduleMap()).map(([name, allowed]) =>
    forbid(`${name}-uses-only-[${allowed.join(", ")}]`, "src/modules/module-map.json says which modules a module may use.",
      { path: `^src/modules/${name}/` }, { path: "^src/modules/[^/]+/", pathNot: [name, ...allowed].map((other) => `^src/modules/${other}/`) })),
];

const rulesForEveryFile = [
  forbid("host-does-not-reach-into-the-core", "Build the module with the function that its <module>.public-api.ts exports.",
    { path: "^src/hosts/" }, { path: "^src/modules/[^/]+/(domain|application)/" }),
  forbid("modules-and-shared-know-no-host", "Take what you need as an argument. A host passes it in.",
    { path: "^src/(modules|shared)/" }, { path: "^src/hosts/" }),
  forbid("shared-knows-no-module", "Move the code to the module that owns it.",
    { path: "^src/shared/" }, { path: "^src/modules/" }),
  forbid("examples-are-for-tests", "Only a .spec uses the .examples of a module.",
    outsideTests("^src/"), { path: "\\.examples\\.ts$" }),
  forbid("no-circle", "Move what both files need to a third file.",
    {}, { circular: true }),
  forbid("every-import-is-found", "No file has this name. The short names are #shared/, #modules/, #hosts/ and #features/.",
    {}, { couldNotResolve: true, path: "^[#.]" }),
];

// A package is known by its folder, or by the name in the import when it is not installed or only its "exports" say where its files are.
// It keeps its types in @types/. A database is opened in a host, so a host may use its package.
function rulesOf({ name, skill, layer, packages, ownFolders, order, apart }) {
  const folders = Object.entries(ownFolders).map(([folder, names]) => architecture.pathOfOwnFiles(folder, names));
  const home = [`^src/modules/[^/]+/${layer}/${name}/`, `^src/hosts/${name}-`, `^src/shared/${name}-responses\\.ts$`, ...folders];
  const outside = { path: "^src/", pathNot: [...home, ...(layer === "infrastructure" ? ["^src/hosts/"] : []), TESTS] };
  const packagePaths = packages.map((one) => (one.startsWith("node:") ? `^(${one}|${one.slice(5)})$` : `(^|node_modules/)(@types/)?${one}(/|$)`));
  const advise = (advice) => `${advice} The skill ${skill} says more.`;
  const rules = [forbid(`nothing-else-relies-on-${name}`, advise("Move what others need to application/ or src/shared/."), outside, { path: home })];
  if (packages.length > 0) rules.push(forbid(`${name}-packages-stay-in-its-folders`, advise(`Use the package in ${layer}/${name}/, and pass on plain data.`), outside, { path: packagePaths }));
  if (folders.length > 0) rules.push(forbid(`${name}-folders-only-connect`, advise(`Import src/hosts/${name}-<system>.host.ts, ${layer}/${name}/ or src/shared/.`), { path: folders }, { path: "^src/", pathNot: [...home, "^src/shared/"] }));
  order.slice(1).forEach((folder, place) => {
    const above = order.slice(0, place + 1).map((one) => `^${one}/`);
    rules.push(forbid(`${name}-${basename(folder)}-does-not-look-up`, advise(`Imports go one way: ${order.join(" > ")}. Pass it in, or move it down.`), { path: `^${folder}/` }, { path: above }));
  });
  for (const folder of apart) {
    const advice = `Two folders in ${folder}/ do not know each other. Put them together where both are used, or move what both need down.`;
    rules.push(forbid(`${name}-${basename(folder)}-stay-apart`, advise(advice), { path: `^${folder}/([^/]+)/` }, { path: `^${folder}/`, pathNot: `^${folder}/$1/` }));
  }
  return rules;
}

module.exports = {
  options: {
    tsPreCompilationDeps: true,
    tsConfig: { fileName: "tsconfig.json" },
    doNotFollow: { path: "node_modules" },
  },
  forbidden: [...coreRules, ...moduleRules, ...rulesForEveryFile, ...architecture.stacks().flatMap(rulesOf)],
};
