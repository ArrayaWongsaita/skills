import { answerTo, type AnyRoute } from "#shared/http";

export function respondWith(route: AnyRoute, answer: unknown): Response {
  const { status, body } = answerTo(route, answer);
  return status === 204 ? new Response(null, { status }) : Response.json(body, { status });
}
