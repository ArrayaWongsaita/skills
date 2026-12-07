const FRAMEWORKS = "node_modules/(express|@nestjs|next|react|@prisma|prisma|commander|reflect-metadata|rxjs)(/|$)";
const PACKAGES = ["npm", "npm-dev", "npm-peer", "npm-optional", "npm-bundled", "npm-no-pkg", "npm-unknown"];
const MODULE = "^src/modules/[^/]+";

module.exports = {
  options: { tsPreCompilationDeps: true, tsConfig: { fileName: "tsconfig.json" }, doNotFollow: { path: "node_modules" } },
  forbidden: [
    { name: "domain-is-pure", severity: "error",
      from: { path: `${MODULE}/domain`, pathNot: "\\.(spec|contract)\\.ts$" },
      to: { path: [`${MODULE}/(application|infrastructure|presentation|composition)`, "^src/shared/(ports|adapters|fakes)", FRAMEWORKS] } },
    { name: "application-is-framework-free", severity: "error",
      from: { path: `${MODULE}/application`, pathNot: "\\.spec\\.ts$" },
      to: { path: [`${MODULE}/(infrastructure|presentation|composition)`, "^src/shared/(adapters|fakes)", FRAMEWORKS] } },
    { name: "domain-uses-no-packages", severity: "error",
      from: { path: `${MODULE}/domain`, pathNot: "\\.(spec|contract)\\.ts$" }, to: { dependencyTypes: PACKAGES } },
    { name: "application-uses-no-packages", severity: "error",
      from: { path: `${MODULE}/application`, pathNot: "\\.spec\\.ts$" }, to: { dependencyTypes: PACKAGES } },
    { name: "core-uses-no-node-builtins", severity: "error",
      from: { path: `${MODULE}/(domain|application)`, pathNot: "\\.(spec|contract)\\.ts$" },
      to: { dependencyTypes: ["core"] } },
    { name: "infrastructure-ignores-presentation", severity: "error",
      from: { path: `${MODULE}/infrastructure` }, to: { path: `${MODULE}/(presentation|composition)` } },
    { name: "presentation-ignores-infrastructure", severity: "error",
      from: { path: `${MODULE}/presentation` }, to: { path: `${MODULE}/infrastructure` } },
    { name: "only-adapters-call-other-modules", severity: "error",
      from: { path: "^src/modules/([^/]+)/", pathNot: "^src/modules/[^/]+/infrastructure/adapters/" },
      to: { path: "^src/modules/", pathNot: "^src/modules/$1/" } },
    { name: "other-modules-only-through-public-api", severity: "error",
      from: { path: "^src/modules/([^/]+)/" },
      to: { path: "^src/modules/([^/]+)/", pathNot: ["^src/modules/$1/", "\\.public-api\\.ts$"] } },
    { name: "value-objects-ignore-entities", severity: "error",
      from: { path: "\\.vo\\.ts$" }, to: { path: "\\.entity\\.ts$" } },
    { name: "rules-stay-pure", severity: "error",
      from: { path: "\\.rule\\.ts$", pathNot: "\\.spec\\.ts$" }, to: { path: "\\.(repository|port|adapter|fake)\\.ts$" } },
    { name: "shared-knows-no-module", severity: "error",
      from: { path: "^src/shared" }, to: { path: "^src/modules" } },
    { name: "no-circular", severity: "error", from: {}, to: { circular: true } },
  ],
};
