// The four rules that no plugin has. eslint.config.mjs turns them on.

const commentsSayWhy = {
  meta: { type: "suggestion", schema: [] },
  create: (context) => ({
    Program() {
      for (const comment of context.sourceCode.getAllComments()) {
        if (/^\s*Why:/.test(comment.value)) continue;
        const isPortGuarantee = comment.type === "Block" && comment.value.startsWith("*") && context.filename.endsWith(".ports.ts");
        if (isPortGuarantee) continue;
        context.report({ loc: comment.loc, message: "Rename or extract until the code says it. Keep a comment only for a reason, and start it with 'Why:'." });
      }
    },
  }),
};

const EXPORTED_FUNCTION = "ExportNamedDeclaration > FunctionDeclaration, ExportNamedDeclaration > VariableDeclaration > VariableDeclarator > :function.init";

const useCasesReturnPlainData = {
  meta: { type: "problem", schema: [] },
  create: (context) => {
    const domainNames = new Set();
    return {
      ImportDeclaration(node) {
        if (node.source.value.includes("/domain/")) node.specifiers.forEach((specifier) => domainNames.add(specifier.local.name));
      },
      [EXPORTED_FUNCTION]({ returnType }) {
        if (!returnType) return;
        for (const token of context.sourceCode.getTokens(returnType)) {
          if (domainNames.has(token.value)) context.report({ node: returnType, message: `Return plain data (a .view.ts type), not "${token.value}" from the domain.` });
        }
      },
    };
  },
};

const TYPE_DECLARATIONS = ["TSTypeAliasDeclaration", "TSInterfaceDeclaration"];

const onlyTheOwnerCasts = {
  meta: { type: "problem", schema: [] },
  create: (context) => {
    const declaredHere = new Set(["const"]);
    return {
      Program(program) {
        for (const statement of program.body) {
          const declaration = statement.declaration ?? statement;
          if (TYPE_DECLARATIONS.includes(declaration.type)) declaredHere.add(declaration.id.name);
        }
      },
      "TSAsExpression, TSTypeAssertion"(node) {
        if (declaredHere.has(node.typeAnnotation.typeName?.name)) return;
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
    "use-cases-return-plain-data": useCasesReturnPlainData,
    "only-the-owner-casts": onlyTheOwnerCasts,
    "imports-keep-their-name": importsKeepTheirName,
  },
};
