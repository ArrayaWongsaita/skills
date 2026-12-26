import "server-only";
import { cache } from "react";
import type { z } from "zod";
import { fieldsOf, methodAndPath, type AnyRoute, type RoutesOf } from "#shared/http";
import { accept, reject, type Details, type Result } from "#shared/result";

/** Where another program is, and what goes with every request to it. */
export type Where = {
  /** Such as "https://api.example.com/v1". */
  readonly address: string;
  /** What says who asks, such as the cookie or the token of the person. It is read again for every request. */
  headers(): Promise<Readonly<Record<string, string>>>;
  /** 10 seconds when it is left out. A request that takes longer is an error, so that no page waits for ever. */
  readonly mostMilliseconds?: number;
};

// --- A program of this project

type FunctionsOf<Module, Routes> = Pick<Module, keyof Routes & keyof Module>;

/** The door of a module that runs in another program: the same functions with the same answers, asked over HTTP by its route table. */
export function doorOverHttp<Module>() {
  return <Routes extends RoutesOf<Module>>(routes: Routes, where: Where): FunctionsOf<Module, Routes> => {
    const functions = Object.entries(routes as Record<string, AnyRoute>).map(([name, route]) => [name, (request: object = {}) => askByRoute(route, fieldsOf(request), where)]);
    return Object.fromEntries(functions) as FunctionsOf<Module, Routes>;
  };
}

async function askByRoute(route: AnyRoute, request: Fields, where: Where): Promise<unknown> {
  const [method, path] = methodAndPath(route);
  const url = urlOf(where, path, request);
  for (const [name, value] of fieldsFor("query", route, request)) for (const one of [value].flat()) url.searchParams.append(name, String(one));
  const inBody = fieldsFor("body", route, request);
  const body = inBody.length > 0 ? Object.fromEntries(inBody) : undefined;
  // A route that is open to everyone gives everyone the same, so its answer can be kept: nothing in "use cache" may read a cookie.
  const headers = route.openTo === "everyone" ? {} : await where.headers();

  const answer = await send(route.route, url, { method, headers, body }, where);
  if (answer.isOk && answer.isJson) return route.refuses === "nothing" ? answer.said : accept(answer.said);
  const { reason, details } = refusalIn(answer.said);
  if (route.refuses !== "nothing" && Object.hasOwn(route.refuses, reason)) return reject(reason, details);
  throw unexpected(route.route, answer);
}

function fieldsFor(place: string, { takes }: AnyRoute, request: Fields): [name: string, value: unknown][] {
  if (takes === "nothing") return [];
  const names = Object.entries(takes).filter(([, source]) => source.place === place).map(([name]) => name);
  return names.filter((name) => request[name] !== undefined).map((name) => [name, request[name]]);
}

// --- An API that is not ours

type Route = `${"GET" | "POST" | "PUT" | "PATCH" | "DELETE"} /${string}`;
type NamesIn<Path extends string> = Path extends `${string}:${infer Name}/${infer Rest}` ? Name | NamesIn<`/${Rest}`> : Path extends `${string}:${infer Name}` ? Name : never;
type Texts = Readonly<Record<string, string>>;
type Request<Asked extends Route, Gives, Reason extends string> = {
  /** What the answer looks like. It is checked: an answer of another shape is an error, and not a page with holes. */
  readonly gives: z.ZodType<Gives>;
  /** The reasons that a person can do something about. Every other one is an error. */
  readonly refuses?: readonly Reason[];
  readonly query?: Texts;
  readonly body?: object;
} & ([NamesIn<Asked>] extends [never] ? { readonly path?: undefined } : { readonly path: Readonly<Record<NamesIn<Asked>, string>> });

/** Without `refuses` it is the answer itself, and with it a Result, as from the door of a module. */
type AnswerOf<Gives, Reason extends string> = [Reason] extends [never] ? Gives : Result<Gives, Reason>;

type Api = Where & {
  /** The reason of a refusal. Give your own when the API does not say it as `reason`. */
  readonly reasonOf?: (refusal: { readonly route: string; readonly status: number; readonly body: unknown }) => string;
};

export type AskApi = ReturnType<typeof apiAt>;

/** Asks an API that is not ours. */
export function apiAt({ reasonOf = ({ body }) => refusalIn(body).reason, ...where }: Api) {
  return async <Gives, const Reason extends string = never, const Asked extends Route = Route>(route: Asked, request: Request<Asked, Gives, Reason>): Promise<AnswerOf<Gives, Reason>> => {
    const { gives, refuses, path = {}, query = {}, body } = request;
    const [method = "", pattern = ""] = route.split(" ");
    const url = urlOf(where, pattern, path);
    for (const [name, value] of Object.entries(query)) url.searchParams.append(name, value);

    const answer = await send(route, url, { method, headers: await where.headers(), body }, where);
    if (answer.isOk) {
      const { success, data, error } = gives.safeParse(answer.said);
      if (!success) throw new Error(`"${route}" answered ${answer.status}, but not what \`gives\` says: ${error.message}`);
      return (refuses ? accept(data) : data) as AnswerOf<Gives, Reason>;
    }
    const reason = refuses?.find((one) => one === reasonOf({ route, status: answer.status, body: answer.said }));
    if (reason) return reject(reason, refusalIn(answer.said).details) as AnswerOf<Gives, Reason>;
    throw unexpected(route, answer);
  };
}

// --- What both do

type Fields = Readonly<Record<string, unknown>>;
type Sent = { readonly method: string; readonly headers: Texts; readonly body?: object };
type Answer = { readonly status: number; readonly isOk: boolean; readonly isJson: boolean; readonly said: unknown };

/** Puts the ids into the path. An id is written so that it stays one: "../users/1" would lead to another address. */
function urlOf({ address }: Where, path: string, ids: Fields): URL {
  const filled = path.replaceAll(/:(\w+)/g, (_, name: string) => {
    const id = String(ids[name] ?? "");
    if (["", ".", ".."].includes(id)) throw new Error(`"${path}" cannot have the ${name} "${id}"`);
    return encodeURIComponent(id);
  });
  return new URL(address.replace(/\/$/, "") + filled);
}

function send(route: string, url: URL, { method, headers, body }: Sent, { mostMilliseconds = 10_000 }: Where): Promise<Answer> {
  const type: Texts = body ? { "content-type": "application/json" } : {};
  const request = JSON.stringify({ method, headers: { accept: "application/json", ...headers, ...type }, body: body && JSON.stringify(body) });
  return (method === "GET" ? askOnce : ask)(route, url.href, request, mostMilliseconds);
}

// Why: two parts of a page that ask the same share one request. Next.js does this for every `fetch`, but not for one with a `signal`.
const askOnce = cache(ask);

async function ask(route: string, url: string, request: string, mostMilliseconds: number): Promise<Answer> {
  const limit = AbortSignal.timeout(mostMilliseconds);
  try {
    const answer = await fetch(url, { ...JSON.parse(request), signal: limit });
    return { status: answer.status, isOk: answer.ok, ...meaningOf(await answer.text()) };
  } catch (error) {
    throw limit.aborted ? new Error(`"${route}" gave no answer within ${mostMilliseconds} ms`) : error;
  }
}

/** What is not JSON stays the text that it is, such as a page of HTML from something between the two programs. */
function meaningOf(text: string): Pick<Answer, "isJson" | "said"> {
  try {
    return { isJson: true, said: text === "" ? undefined : JSON.parse(text) };
  } catch {
    return { isJson: false, said: text };
  }
}

function refusalIn(said: unknown): { readonly reason: string; readonly details: Details } {
  const { reason, ...details } = typeof said === "string" ? {} as Fields : fieldsOf(said);
  return { reason: typeof reason === "string" ? reason : "", details: details as Details };
}

function unexpected(route: string, { status, said }: Answer): Error {
  return new Error(`"${route}" answered ${status} ${refusalIn(said).reason || JSON.stringify(said)?.slice(0, 200)}`);
}
