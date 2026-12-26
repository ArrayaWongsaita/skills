// The five rules that no plugin has. eslint.config.mjs turns them on.

const commentsSayWhy = {
  meta: { type: "suggestion", schema: [] },
  create: (context) => ({
    Program() {
      let lineAfterTheReason = 0;
      for (const comment of context.sourceCode.getAllComments()) {
        const { start, end } = comment.loc;
        const standsAlone = context.sourceCode.getTokenBefore(comment)?.loc.end.line !== start.line;
        const goesOn = comment.type === "Line" && standsAlone && start.line === lineAfterTheReason;
        if (goesOn || /^[\s*]*Why:/.test(comment.value)) {
          lineAfterTheReason = end.line + 1;
          continue;
        }
        const isPortGuarantee = comment.type === "Block" && comment.value.startsWith("*") && context.filename.endsWith(".ports.ts");
        if (isPortGuarantee) continue;
        context.report({ loc: comment.loc, message: "Rename or extract until the code says it. Keep a comment only for a reason, and start it with 'Why:'." });
      }
    },
  }),
};

const RETURN_TYPE = ":matches(ExportNamedDeclaration > FunctionDeclaration, ExportNamedDeclaration > VariableDeclaration > VariableDeclarator > :function.init) > TSTypeAnnotation.returnType";
const EXPORTED_TYPE = "ExportNamedDeclaration > :matches(TSTypeAliasDeclaration, TSInterfaceDeclaration)";
const NAME_OF_A_TYPE = ":matches(TSTypeReference, TSTypeQuery, TSQualifiedName, TSInterfaceHeritage) > Identifier";

const onlyPlainDataLeaves = {
  meta: { type: "problem", schema: [] },
  create: (context) => {
    const notPlain = new Set(["Date"]);
    // Why: the reasons of a refusal are texts, also when the domain lists them.
    const isPlain = (name) => name.endsWith("Rejection");
    const refuse = (node, name) => context.report({ node, message: `Return plain data (a .view.ts type), not "${name}". A moment leaves as ISO text.` });
    const check = (node) => notPlain.has(node.name) && refuse(node, node.name);
    return {
      ImportDeclaration(node) {
        if (!node.source.value.includes("/domain/")) return;
        for (const { local } of node.specifiers) if (!isPlain(local.name)) notPlain.add(local.name);
      },
      [`${RETURN_TYPE} ${NAME_OF_A_TYPE}`]: check,
      [`${EXPORTED_TYPE} ${NAME_OF_A_TYPE}`](node) {
        if (context.filename.endsWith(".view.ts")) check(node);
      },
      ExportSpecifier: ({ local }) => check(local),
      "ExportNamedDeclaration, ExportAllDeclaration"({ source }) {
        if (source?.value.includes("/domain/")) refuse(source, source.value);
      },
    };
  },
};

function functionIn(declaration) {
  const value = declaration?.type === "VariableDeclaration" ? declaration.declarations[0].init : declaration;
  return /Function/.test(value?.type) ? value : undefined;
}

const useCasesExportOneFunction = {
  meta: { type: "problem", schema: [] },
  create: (context) => ({
    Program(program) {
      const exported = program.body.filter(({ type, exportKind }) => type.startsWith("Export") && exportKind !== "type");
      const [first, second] = exported;
      const useCase = first?.type === "ExportNamedDeclaration" ? functionIn(first.declaration) : undefined;
      if (useCase && !second && useCase.params.length <= 2) return;
      context.report({ node: second ?? first ?? program, message: "This file exports one function, written as `export async function`, and its types: (request, needs) or (needs) in a use case, (thing, needs) in a step." });
    },
  }),
};

const TYPE_DECLARATIONS = ["TSTypeAliasDeclaration", "TSInterfaceDeclaration"];

const onlyTheOwnerCasts = {
  meta: { type: "problem", schema: [] },
  create: (context) => {
    const declaredHere = new Set(["const"]);
    const imported = new Set();
    return {
      Program(program) {
        for (const statement of program.body) {
          const declaration = statement.declaration ?? statement;
          if (TYPE_DECLARATIONS.includes(declaration.type)) declaredHere.add(declaration.id.name);
          if (statement.type === "ImportDeclaration") statement.specifiers.forEach((specifier) => imported.add(specifier.local.name));
        }
      },
      "TSAsExpression, TSTypeAssertion"(node) {
        const names = context.sourceCode.getTokens(node.typeAnnotation).map(({ value }) => value);
        if (names.some((name) => declaredHere.has(name)) && !names.some((name) => imported.has(name))) return;
        context.report({ node, message: "Only the file that declares a type may turn a value into it: call the function there that checks the value first." });
      },
    };
  },
};

const importsKeepTheirName = {
  meta: { type: "suggestion", schema: [] },
  create: (context) => ({
    ImportSpecifier(node) {
      if (node.imported.name === node.local.name) return;
      context.report({ node, message: "Give it a name of its own where it is declared, instead of renaming it here. A rule is named after what it decides, a use case after the request." });
    },
  }),
};

export default {
  rules: {
    "comments-say-why": commentsSayWhy,
    "only-plain-data-leaves": onlyPlainDataLeaves,
    "use-cases-export-one-function": useCasesExportOneFunction,
    "only-the-owner-casts": onlyTheOwnerCasts,
    "imports-keep-their-name": importsKeepTheirName,
  },
};
