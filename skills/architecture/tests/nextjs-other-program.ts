// Programs that the specs of arch-nextjs talk to. Each is stopped after its test.
import { once } from "node:events";
import { createServer, type RequestListener } from "node:http";
import type { AddressInfo } from "node:net";
import { afterEach } from "vitest";

const stops: (() => unknown)[] = [];
afterEach(async () => {
  await Promise.all(stops.splice(0).map((stop) => stop()));
});

export function stopAfterTheTest<Program extends { close(): unknown }>(program: Program): Program {
  stops.push(() => program.close());
  return program;
}

/** Starts a program that answers as `answer` does, and gives its address. */
export async function otherProgram(answer: RequestListener): Promise<string> {
  const server = createServer(answer).listen(0, "127.0.0.1");
  await once(server, "listening");
  stops.push(() => (server.closeAllConnections(), server.close()));
  return `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
}
