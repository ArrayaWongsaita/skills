export type Accepted<Value> = { readonly ok: true; readonly value: Value };
export type Rejected<Rejection> = { readonly ok: false; readonly error: Rejection };
export type Result<Value, Rejection> = Accepted<Value> | Rejected<Rejection>;

export const accept = <Value>(value: Value): Accepted<Value> => ({ ok: true, value });
export const reject = <Rejection>(error: Rejection): Rejected<Rejection> => ({ ok: false, error });

export const isRejected = <Value, Rejection>(result: Result<Value, Rejection>): result is Rejected<Rejection> =>
  result.ok === false;
export const isAccepted = <Value, Rejection>(result: Result<Value, Rejection>): result is Accepted<Value> =>
  result.ok === true;
