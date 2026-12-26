import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";
import architecture from "./scripts/architecture.cjs";
import house from "./scripts/house-rules.mjs";

const DOMAIN = "src/{modules/*/domain/**/*,shared/*.value}.ts";
const APPLICATION = "src/{modules/*/application/**/*,shared/*.ports}.ts";
const USE_CASES = "src/modules/*/application/**/*.{use-case,step}.ts";
const VIEWS = "src/modules/*/application/**/*.view.ts";
const TESTS = ["**/*.{spec,examples}.ts", "test/**/*.ts"];

const avoid = (selector, message) => ({ selector, message });

const wordsOverSymbols = [
  avoid("UnaryExpression[operator='!']", "Write not(...), isMissing(...) or a condition that is named for the bad case."),
  avoid("BinaryExpression[operator=/^!==?$/]", "Name the condition as a word instead of using '!=='."),
  avoid("CallExpression[callee.name='not'] > :matches(BinaryExpression, LogicalExpression)", "Name the condition, or its opposite, instead of comparing inside not(...)."),
  avoid("BinaryExpression > Literal[raw='null']", "Write isMissing(...) or isPresent(...)."),
  avoid("BinaryExpression > Identifier[name='undefined']", "Write isMissing(...) or isPresent(...)."),
  avoid("BinaryExpression > Literal[value='undefined']", "Write isMissing(...) or isPresent(...)."),
  avoid("BinaryExpression > Literal[raw=/^(true|false)$/]", "Write the condition itself, or not(...)."),
  avoid("BinaryExpression[operator='in']", "Ask for a status, or isPresent(...) about a field that may be null: a row of the database has every field."),
  avoid("ConditionalExpression", "Write one if per branch instead of '? :'."),
  avoid("LogicalExpression[operator='??'], AssignmentExpression[operator='??=']", "Ask isMissing(...) and name the default."),
  avoid("ChainExpression", "Ask isMissing(...) first instead of '?.'."),
  avoid("LogicalExpression[operator='||'] > LogicalExpression[operator='&&'], LogicalExpression[operator='&&'] > LogicalExpression[operator='||']", "Give each group of conditions its own name."),
  avoid("IfStatement > LogicalExpression.test", "Give the condition a name."),
  avoid("ForStatement, ForInStatement, WhileStatement, DoWhileStatement", "Write for...of, or a named list function."),
  avoid(":not(VariableDeclarator) > Identifier > TSTypeAnnotation > TSBooleanKeyword, :function > AssignmentPattern > Literal.right[raw=/^(true|false)$/]", "A true/false argument says nothing where it is called: name it in an object, or write two functions."),
];

const coreStaysPure = [
  avoid("ClassDeclaration, ClassExpression", "Write a readonly type and functions that return a new value."),
  avoid(":matches(Program, ExportNamedDeclaration) > VariableDeclaration[kind!='const']", "Keep nothing between two calls: take the value as an argument and return the new one."),
  avoid("TSPropertySignature[optional=true]:not(TSTypeAliasDeclaration[id.name=/Request$/] *), :function > :matches(Identifier, ObjectPattern).params[optional=true]", "Write '| null' instead of '?': with '?' nobody notices that it was forgotten. Only a type named ...Request may have one."),
  avoid("ExportAllDeclaration, ExportNamedDeclaration:not([declaration])", "Export it where it is written, and import it from there: a second address is one more file to open."),
  avoid("ThrowStatement", "Return reject(...). Only the outer layers throw, when something is broken."),
  avoid("NewExpression[callee.name='Date'][arguments.length=0], CallExpression[callee.name='Date']", "Take the time from the clock port and pass it in."),
  avoid("MemberExpression[object.name='Date'][property.name='now']", "Take the time from the clock port and pass it in."),
  avoid("MemberExpression[object.name='Math'][property.name='random']", "Take it from a port and pass it in."),
];

const domainOnlyDecides = [
  avoid("AwaitExpression, :function[async=true], TSTypeReference > Identifier[name='Promise']", "The domain decides, it never waits: load the data in the use case."),
  avoid("AssignmentExpression > MemberExpression.left, UpdateExpression > MemberExpression, UnaryExpression[operator='delete'], CallExpression[callee.object.name='Object'][callee.property.name='assign']", "Return a new value instead of changing this one."),
  avoid("CallExpression[callee.property.name=/^set(UTC)?(Date|FullYear|Month|Hours|Minutes|Seconds|Milliseconds|Time)$/]", "Make a new Date instead of changing this one."),
  avoid("TSPropertySignature:not([readonly=true])", "Mark the field readonly."),
  avoid(":matches(TSArrayType, TSTupleType, TSTypeReference[typeName.name=/^(Array|Map|Set)$/]):not(TSTypeOperator[operator='readonly'] > *):not(VariableDeclarator > Identifier > TSTypeAnnotation *)", "Write readonly before the list, or use ReadonlyMap or ReadonlySet."),
];

const NO_PROMISE = "[returnType.typeAnnotation.typeName.name!='Promise']";
const useCaseOnlyCoordinates = [
  avoid(`ExportNamedDeclaration > FunctionDeclaration${NO_PROMISE}, ExportNamedDeclaration > VariableDeclaration > VariableDeclarator > :function.init${NO_PROMISE}`, "Return a promise, so that a database or another server fits behind the ports."),
  avoid("BinaryExpression, LogicalExpression, AssignmentExpression[operator!='='], UpdateExpression, UnaryExpression[operator=/^[-+~]$/]", "A use case does not calculate or compare: move this to a named function in domain/."),
  avoid("Literal[raw=/^[0-9]/]", "A number here is a business rule: name it in domain/."),
];

const globalsTheCoreCannotTouch = ["fetch", "crypto", "process", "console", "performance", "setTimeout", "setInterval"].map((name) => ({
  name,
  message: "The core does not touch the outside world: ask for it through a port.",
}));

const settingsOfStacks = await Promise.all(architecture.stacks().flatMap(({ lint }) => (lint ? [import(pathToFileURL(resolve(lint)).href)] : [])));

export default defineConfig(
  ...settingsOfStacks.map((settings) => settings.default),
  { ignores: ["node_modules/**", "*.config.*", ".dependency-cruiser.cjs", "scripts/**"] },
  { files: ["src/**/*.ts", "test/**/*.ts"], languageOptions: { parser: tseslint.parser, parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname } }, rules: { "no-duplicate-imports": "error" } },
  {
    files: [DOMAIN, APPLICATION],
    ignores: TESTS,
    linterOptions: { noInlineConfig: true },
    plugins: { "@typescript-eslint": tseslint.plugin, house },
    rules: {
      "house/comments-say-why": "error",
      "house/only-the-owner-casts": "error",
      "house/imports-keep-their-name": "error",
      "@typescript-eslint/strict-boolean-expressions": ["error", { allowString: false, allowNumber: false, allowNullableObject: false }],
      "@typescript-eslint/no-non-null-assertion": "error",
      "max-params": ["error", { max: 3 }],
      "max-depth": ["error", { max: 2 }],
      "id-length": ["error", { min: 2 }],
      "no-restricted-globals": ["error", { globals: globalsTheCoreCannotTouch, checkGlobalObject: true }],
      "no-restricted-syntax": ["error", ...wordsOverSymbols, ...coreStaysPure],
    },
  },
  { files: [DOMAIN], ignores: TESTS, rules: { "no-restricted-syntax": ["error", ...wordsOverSymbols, ...coreStaysPure, ...domainOnlyDecides] } },
  { files: [USE_CASES, VIEWS], ignores: TESTS, rules: { "house/only-plain-data-leaves": "error" } },
  { files: [USE_CASES], ignores: TESTS, rules: { "house/use-cases-export-one-function": "error", "@typescript-eslint/explicit-module-boundary-types": "error", "no-restricted-syntax": ["error", ...wordsOverSymbols, ...coreStaysPure, ...useCaseOnlyCoordinates] } },
);
