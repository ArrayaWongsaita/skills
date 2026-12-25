import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { afterEach, describe, expect, it } from "vitest";
import { askApi, fieldsOf, numberFrom, refusalBody, textFrom } from "#shared/http";
import { accept, reject } from "#shared/result";

const running: Array<{ close(): void }> = [];
afterEach(() => running.splice(0).forEach((server) => server.close()));

async function apiThatAnswers(status: number, body: string): Promise<string> {
  const server = createServer((_request, response) => response.writeHead(status).end(body));
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  running.push(server);
  return `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
}

describe("reading a request body", () => {
  it("finds no fields in a missing body", () => {
    expect([fieldsOf(undefined), fieldsOf(null)]).toEqual([{}, {}]);
  });

  it("keeps a field of the right type and refuses to guess the others", () => {
    expect([textFrom("a"), textFrom(undefined), textFrom({}), textFrom(5)]).toEqual(["a", "", "", ""]);
    expect([numberFrom(0), numberFrom(null), numberFrom("2"), numberFrom(true)]).toEqual([0, NaN, NaN, NaN]);
  });
});

describe("asking a module over HTTP", () => {
  it("gives the accepted value, or nothing when the answer has no body", async () => {
    expect(await askApi("GET", await apiThatAnswers(200, '{"id":"o1"}'))).toEqual(accept({ id: "o1" }));
    expect(await askApi("PUT", await apiThatAnswers(204, ""))).toEqual(accept(undefined));
  });

  it("gives the refusal with its details", async () => {
    const refusal = reject("insufficient-stock", { available: 1 });
    expect(await askApi("POST", await apiThatAnswers(409, JSON.stringify(refusalBody(refusal))))).toEqual(refusal);
  });

  it("keeps the reason of a refusal that also has a detail named reason", () => {
    expect(refusalBody(reject("order-is-locked", { reason: "audit" }))).toEqual({ reason: "order-is-locked" });
  });

  it("throws, naming the address and the status, when the other side is broken or does not answer in JSON", async () => {
    await expect(askApi("GET", await apiThatAnswers(500, '{"reason":"something-broke"}'))).rejects.toThrow(/GET http.* answered 500/);
    await expect(askApi("GET", await apiThatAnswers(502, "<html>Bad gateway</html>"))).rejects.toThrow(/answered 502/);
    await expect(askApi("GET", await apiThatAnswers(200, "<html>Sign in</html>"))).rejects.toThrow(/answered 200/);
  });
});
