import { refusalBody, type StatusByReason } from "#shared/http";
import { isRejected, type Result } from "#shared/result";

export function respondWith<Value, Reason extends string>(result: Result<Value, Reason>, rejected: StatusByReason<Reason>): Response {
  if (isRejected(result)) return Response.json(refusalBody(result), { status: rejected[result.reason] });
  return Response.json(result.value);
}
