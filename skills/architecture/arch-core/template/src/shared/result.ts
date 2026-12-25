export type Details = Readonly<Record<string, string | number>>;

export type Accepted<Value> = { readonly accepted: true; readonly value: Value };
export type Rejected<Reason extends string> = { readonly accepted: false; readonly reason: Reason; readonly details: Details };
export type Result<Value, Reason extends string> = Accepted<Value> | Rejected<Reason>;

export function accept<Value>(value: Value): Accepted<Value> {
  return { accepted: true, value };
}

export function reject<Reason extends string>(reason: Reason, details: Details = {}): Rejected<Reason> {
  return { accepted: false, reason, details };
}

export function isAccepted<Value, Reason extends string>(result: Result<Value, Reason>): result is Accepted<Value> {
  return result.accepted;
}

export function isRejected<Value, Reason extends string>(result: Result<Value, Reason>): result is Rejected<Reason> {
  return !result.accepted;
}
