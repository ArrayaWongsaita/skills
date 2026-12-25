import { accept, isAccepted, reject, type Accepted, type Details, type Rejected, type Result } from "#shared/result";

export type StatusByReason<Reason extends string> = Readonly<Record<Reason, number>>;

export const bodyIsNotJson = { reason: "body-is-not-json" };
export const notSignedIn = { reason: "not-signed-in" };
export const somethingBroke = { reason: "something-broke" };

export function refusalBody({ reason, details }: Rejected<string>) {
  return { ...details, reason };
}

export function fieldsOf(body: unknown): Readonly<Record<string, unknown>> {
  return (body ?? {}) as Record<string, unknown>;
}

export function textFrom(field: unknown): string {
  return typeof field === "string" ? field : "";
}

export function numberFrom(field: unknown): number {
  return typeof field === "number" ? field : Number.NaN;
}

export async function askApi<Value, Reason extends string>(method: string, url: string, body?: unknown): Promise<Result<Value, Reason>> {
  const response = await fetch(url, { method, headers: { "content-type": "application/json" }, body: JSON.stringify(body), cache: "no-store" });
  const text = await response.text();
  const answer = jsonIn(text);
  if (response.ok && (text === "" || answer !== undefined)) return accept(answer as Value);
  const { reason, ...details } = fieldsOf(answer);
  const isRefusal = response.status >= 400 && response.status < 500 && typeof reason === "string";
  if (isRefusal) return reject(reason as Reason, details as Details);
  throw new Error(`${method} ${url} answered ${response.status}: ${text.slice(0, 200)}`);
}

function jsonIn(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

// --- The route table of a module: `export const ticketsRoutes = { … } satisfies RoutesOf<Tickets>`

/** Reads one field: from a JSON body, or from the text of an address. What does not fit becomes a value that the domain refuses. */
export type AnyReader<Value = unknown> = { readonly inBody: (field: unknown) => Value; readonly inAddress: (given: unknown) => Value };
/** `reads` is only for the compiler: an optional field that is forgotten, or read without `optional`, does not compile, also in a list. */
export type Reader<Value> = AnyReader<Value> & { readonly reads?: EveryField<Value> };
type EveryField<Value> = Value extends string ? "text" : { readonly [Name in keyof Value]-?: [EveryField<Value[Name]>, undefined extends Value[Name] ? "may be missing" : "is there"] };
type MissingAllowed<Value> = Reader<Value> & { readonly mayBeMissing: true };

export const text: Reader<string> = { inBody: textFrom, inAddress: textFrom };
export const number: Reader<number> = { inBody: numberFrom, inAddress: numberInText };
/** Only true is yes, so name the field in a way that makes no the safe answer. */
export const yesOrNo: Reader<boolean> = { inBody: (field) => field === true, inAddress: (given) => given === "true" };

/** For a field with a question mark. When it is missing, the request does not have it either. */
export function optional<Value>({ inBody, inAddress }: Reader<Value>): MissingAllowed<Value | undefined> {
  return {
    mayBeMissing: true,
    inBody: (field) => (field === undefined ? undefined : inBody(field)),
    inAddress: (given) => (given === undefined ? undefined : inAddress(given)),
  };
}

/** For a field where null has a meaning of its own, such as "no limit". */
export function orNone<Value>({ inBody, inAddress }: Reader<Value>): Reader<Value | null> {
  return { inBody: (field) => (field === null ? null : inBody(field)), inAddress };
}

/** What is not a list gives one unreadable item: an empty list would be accepted, and could replace a stored one. */
export function listOf<Item>({ inBody, inAddress }: Reader<Item>): Reader<readonly Item[]> {
  return {
    inBody: (field) => (Array.isArray(field) ? field.map((item) => inBody(item)) : [inBody(undefined)]),
    inAddress: (given) => [given].flat().map((item) => inAddress(item)),
  };
}

export function fields<Value extends object>(readers: { readonly [Name in keyof Value]-?: ReaderFor<Value[Name]> }): Reader<Value> {
  const all = Object.entries<AnyReader>(readers);
  const inBody = (field: unknown) => present(all.map(([name, reader]) => [name, reader.inBody(ownField(field, name))])) as Value;
  return { inBody, inAddress: () => inBody(undefined) };
}

/** Where a field of the request comes from. It has the same name on both sides. */
export type Source = { readonly place: "sign-in" | "path" | "query" | "body"; readonly read: AnyReader };
type AlwaysThere = { readonly place: "sign-in" | "path"; readonly read: Reader<string> };
export const fromSignIn: AlwaysThere = { place: "sign-in", read: text };
export const fromPath: AlwaysThere = { place: "path", read: text };
export const fromQuery = <Read extends AnyReader>(read: Read) => ({ place: "query", read }) as const;
export const fromBody = <Read extends AnyReader>(read: Read) => ({ place: "body", read }) as const;

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
type ReaderFor<Value> = undefined extends Value ? MissingAllowed<Value> : Reader<Value>;
type SourceFor<Value> = { readonly place: "query" | "body"; readonly read: ReaderFor<Value> } | (string extends Value ? AlwaysThere : never);
type SourcesOf<Request> = { readonly [Name in keyof Request]-?: SourceFor<Request[Name]> };
type TakesOf<Asked extends readonly unknown[]> = Asked extends readonly []
  ? "nothing"
  : Required<Asked> extends readonly [infer Request extends object]
    ? SourcesOf<Request>
    : never;
type ResultIn<Answer> = Extract<Answer, Accepted<unknown> | Rejected<string>>;
type RefusesOf<Answer> = [ResultIn<Answer>] extends [never] ? "nothing" : StatusByReason<Extract<Answer, Rejected<string>>["reason"]> & object;

export type Route<Ask> = Ask extends (...request: infer Asked) => infer Answer
  ? {
      readonly route: `${Method} /${string}`;
      /** Without it a sign-in is needed, and the function is told who asks. */
      readonly openTo?: "everyone" | "everyone who is signed in";
      readonly takes: TakesOf<Asked>;
      /** `{}` for a function that gives a Result and never refuses. */
      readonly refuses: RefusesOf<Awaited<Answer>>;
    }
  : never;

/** A function of the module without a route cannot be reached over HTTP. */
export type RoutesOf<Module> = { readonly [Name in keyof Module]?: Route<Module[Name]> };

// --- What the code of a stack does with the table

export type AnyRoute = {
  readonly route: string;
  readonly openTo?: string;
  readonly takes: "nothing" | Readonly<Record<string, Source>>;
  readonly refuses: "nothing" | Readonly<Record<string, number>>;
};
export type Asked = { readonly signedInId: string; readonly path: object; readonly query: object; readonly body: unknown };

export function methodAndPath({ route }: AnyRoute): [Method, string] {
  const [method, path] = route.split(" ");
  return [method as Method, path ?? ""];
}

export function requestFrom(route: AnyRoute, { signedInId, path, query, body }: Asked): Record<string, unknown> {
  const readFrom = {
    "sign-in": () => signedInId,
    path: (name: string, reader: AnyReader) => reader.inAddress(ownField(path, name)),
    query: (name: string, reader: AnyReader) => reader.inAddress(ownField(query, name)),
    body: (name: string, reader: AnyReader) => reader.inBody(ownField(body, name)),
  };
  return present(sourcesOf(route).map(([name, { place, read }]) => [name, readFrom[place](name, read)]));
}

export function answerTo(route: AnyRoute, answer: unknown): { readonly status: number; readonly body?: unknown } {
  if (route.refuses === "nothing") return successOf(route, answer);
  const result = answer as Result<unknown, string>;
  if (isAccepted(result)) return successOf(route, result.value);
  const status = ownField(route.refuses, result.reason);
  if (typeof status !== "number") throw new Error(`"${route.route}" has no status for "${result.reason}"`);
  return { status, body: refusalBody(result) };
}

/** What is wrong with a table that compiles. A server with a fault must not start. */
export function faultsOf(routes: Readonly<Record<string, AnyRoute | undefined>>): string[] {
  const names = new Map<string, string>();
  return Object.entries(routes).flatMap(([name, route]) => {
    if (route === undefined) return [];
    const address = route.route.replaceAll(/:\w+/g, ":");
    const sameAddress = names.get(address);
    names.set(address, name);
    return [...faultsOfRoute(route), ...(sameAddress ? [`${sameAddress} has the same address`] : [])].map((fault) => `${name}: ${fault}`);
  });
}

function faultsOfRoute(route: AnyRoute): string[] {
  const [method, path] = methodAndPath(route);
  const namesFrom = (wanted: string) => sourcesOf(route).filter(([, { place }]) => place === wanted).map(([name]) => name);
  const inPath = Array.from(path.matchAll(/:(\w+)/g), ([, name = ""]) => name);
  const fromThePath = namesFrom("path");
  const whoAsks = namesFrom("sign-in");
  return [
    ...(path.includes("?") ? [`"${path}" is an address without a question mark. Use fromQuery`] : []),
    ...inPath.filter((name, index) => inPath.indexOf(name) < index).map((name) => `"${path}" has :${name} twice`),
    ...fromThePath.filter((name) => !inPath.includes(name)).map((name) => `${name} comes from the path, but "${path}" has no :${name}`),
    ...inPath.filter((name) => !fromThePath.includes(name)).map((name) => `nothing takes :${name} of "${path}"`),
    ...(method === "GET" ? namesFrom("body").map((name) => `${name} comes from the body, but a GET has none`) : []),
    ...(route.openTo === "everyone" ? whoAsks.map((name) => `${name} comes from the sign-in, but the route is open to everyone`) : []),
    ...(route.openTo === undefined && whoAsks.length === 0 ? ["nothing says who asks. Take a field from the sign-in, or write openTo"] : []),
    ...Object.entries(route.refuses === "nothing" ? {} : route.refuses)
      .filter(([, status]) => status < 400 || status > 499)
      .map(([reason, status]) => `"${reason}" has the status ${status}. A refusal has one from 400 to 499`),
  ];
}

function successOf(route: AnyRoute, value: unknown) {
  if (value === undefined) return { status: 204 };
  return { status: methodAndPath(route)[0] === "POST" ? 201 : 200, body: value };
}

function sourcesOf({ takes }: AnyRoute): [string, Source][] {
  return takes === "nothing" ? [] : Object.entries(takes);
}

function numberInText(given: unknown): number {
  const digits = textFrom(given);
  return /^-?\d+(\.\d+)?$/.test(digits) ? Number(digits) : Number.NaN;
}

/** Not what every object or text has by itself, such as "constructor" or "length". */
function ownField(given: unknown, name: string): unknown {
  if (typeof given !== "object" || given === null || !Object.hasOwn(given, name)) return undefined;
  return (given as Record<string, unknown>)[name];
}

/** A missing optional field stays away: as undefined it would overwrite a value in a spread. */
function present(read: [string, unknown][]): Record<string, unknown> {
  return Object.fromEntries(read.filter(([, value]) => value !== undefined));
}
