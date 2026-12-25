import { accept, reject, type Details, type Rejected, type Result } from "#shared/result";

export type StatusByReason<Reason extends string> = Readonly<Record<Reason, number>>;

export const bodyIsNotJson = { reason: "body-is-not-json" };
export const somethingBroke = { reason: "something-broke" };

export function refusalBody({ reason, details }: Rejected<string>) {
  return { reason, ...details };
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
