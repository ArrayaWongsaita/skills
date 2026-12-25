// The template of arch-nestjs with a made-up module, run by test_nestjs.py.
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { Agent, request as askOver, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { connect } from "node:tls";
import { Controller, Get, Logger, Post, Req, Res } from "@nestjs/common";
import type { NestNodeApplication } from "@nestjs/platform-node";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createServer, runOnce, runServer, startJobs, stopOnSignal } from "#hosts/nestjs-server.host";
import { fromBody, fromPath, fromQuery, fromSignIn, listOf, number, optional, orNone, text, type RoutesOf } from "#shared/http";
import { byCookie, cookieIn, endpointsOf, Public, SignedInId } from "#shared/nestjs-responses";
import { accept, reject, type Result } from "#shared/result";

type Note = { readonly writerId: string; readonly noteId: string; readonly words: string };
type Notes = {
  write(request: { readonly writerId: string; readonly words: string; readonly tags?: readonly string[]; readonly most?: number | null }): Promise<Result<unknown, "words-are-missing">>;
  show(request: { readonly writerId: string; readonly noteId: string }): Promise<Result<Note, "note-is-unknown">>;
  remove(request: { readonly writerId: string; readonly noteId: string }): Promise<Result<void, "note-is-unknown">>;
  list(request: { readonly page: number }): Promise<Result<number, "page-is-invalid">>;
  rules(): Promise<{ readonly accepted: boolean }>;
  clean(): Promise<void>;
};

const unknownNote = { "note-is-unknown": 404 };
const notesRoutes = {
  write: {
    route: "POST /notes",
    takes: { writerId: fromSignIn, words: fromBody(text), tags: fromBody(optional(listOf(text))), most: fromBody(optional(orNone(number))) },
    refuses: { "words-are-missing": 422 },
  },
  show: { route: "GET /notes/:noteId", takes: { writerId: fromSignIn, noteId: fromPath }, refuses: unknownNote },
  remove: { route: "DELETE /notes/:noteId", takes: { writerId: fromSignIn, noteId: fromPath }, refuses: unknownNote },
  list: { route: "GET /notes", openTo: "everyone", takes: { page: fromQuery(number) }, refuses: { "page-is-invalid": 422 } },
  rules: { route: "GET /rules", openTo: "everyone who is signed in", takes: "nothing", refuses: "nothing" },
} satisfies RoutesOf<Notes>;

function notes(changed: Partial<Notes> = {}): Notes {
  const stored = new Map<string, Note>();
  const noteOf = ({ writerId, noteId }: { writerId: string; noteId: string }) => (stored.get(noteId)?.writerId === writerId ? stored.get(noteId) : undefined);
  return {
    async write(request) {
      if (request.words === "") return reject("words-are-missing");
      const noteId = `n${stored.size + 1}`;
      stored.set(noteId, { writerId: request.writerId, words: request.words, noteId });
      return accept({ ...request, noteId });
    },
    async show(request) {
      const note = noteOf(request);
      return note ? accept(note) : reject("note-is-unknown");
    },
    async remove(request) {
      if (!noteOf(request)) return reject("note-is-unknown");
      stored.delete(request.noteId);
      return accept(undefined);
    },
    list: async ({ page }) => (Number.isInteger(page) ? accept(page) : reject("page-is-invalid", { page: String(page) })),
    rules: async () => ({ accepted: false }),
    clean: async () => undefined,
    ...changed,
  };
}

@Controller()
class SessionController {
  @Post("sign-out")
  signOut(@SignedInId() writerId: string, @Res({ passthrough: true }) response: { setHeader(name: string, value: string): void }) {
    response.setHeader("set-cookie", "session=; Max-Age=0; Path=/; HttpOnly");
    return { writerId };
  }

  @Public()
  @Get("about")
  about() {
    return { about: "notes" };
  }

  @Get("inside")
  inside() {
    return { inside: true };
  }
}

@Public()
@Controller()
class ByteController {
  @Post("pictures")
  async addPicture(@Req() request: IncomingMessage) {
    let bytes = 0;
    for await (const part of request) bytes += (part as Buffer).length;
    return { bytes };
  }

  @Post("hooks")
  takeHook(@Req() request: { readonly rawBody: Buffer; readonly body: unknown }) {
    return { sent: request.rawBody.toString(), read: request.body };
  }

  @Get("half")
  async sendHalf(@Res() response: ServerResponse) {
    await new Promise((resolve) => response.writeHead(200).write("half", resolve));
    throw new Error("the disk is gone");
  }

  @Get("mine")
  showMine(@SignedInId() writerId: string) {
    return { writerId };
  }
}

const logged: string[] = [];
const opened: NestNodeApplication[] = [];
beforeEach(() => {
  logged.length = 0;
  const keep = (...said: unknown[]) => void logged.push(said.map((one) => (one instanceof Error ? one.stack : String(one))).join(" "));
  Logger.overrideLogger({ log: () => undefined, warn: keep, error: keep });
});
afterEach(async () => {
  await Promise.all(opened.splice(0).map((app) => app.close()));
});

type Options = Partial<Parameters<typeof createServer>[0]> & { readonly module?: Notes };
async function serverWith({ module = notes(), ...options }: Options = {}) {
  const app = await createServer({
    controllers: [endpointsOf<Notes>("Notes", module, notesRoutes), SessionController],
    signIn: { signedInIdOf: async ({ authorization }) => (typeof authorization === "string" ? authorization : null) },
    isHealthy: async () => undefined,
    ...options,
  });
  opened.push(app);
  await app.init();
  return app;
}

async function asking(options?: Options) {
  const app = await serverWith(options);
  return async (asked: string, { as = "ann", body, headers = {} }: { as?: string | null; body?: string; headers?: Record<string, string> } = {}) => {
    const [method, url] = asked.split(" ") as ["GET", string];
    const answer = await app.inject({ method, url, payload: body, headers: { ...(as ? { authorization: as } : {}), ...headers } });
    return { status: answer.statusCode, body: isJson(answer.headers["content-type"]) ? answer.json() : answer.body || undefined, headers: answer.headers };
  };
}

const isJson = (type: unknown) => String(type).startsWith("application/json");
const told = ({ status, body }: { status: number; body: unknown }) => [status, body];

describe("a route of a table", () => {
  it("answers accepted, refused, unreadable and broken requests as the contract says", async () => {
    const ask = await asking({ module: notes({ show: async () => Promise.reject(new Error("password=hunter2")) }) });
    expect(told(await ask("POST /notes", { body: '{"words":"hi","writerId":"eve","price":0}' }))).toEqual([201, { writerId: "ann", words: "hi", noteId: "n1" }]);
    expect(told(await ask("GET /notes?page=2", { as: null }))).toEqual([200, 2]);
    expect(told(await ask("DELETE /notes/n1"))).toEqual([204, undefined]);
    expect(told(await ask("GET /rules"))).toEqual([200, { accepted: false }]);
    expect(told(await ask("POST /notes", { body: "{}" }))).toEqual([422, { reason: "words-are-missing" }]);
    expect(told(await ask("GET /notes", { as: null }))).toEqual([422, { reason: "page-is-invalid", page: "NaN" }]);
    expect(told(await ask("POST /notes", { body: '{"words":' }))).toEqual([400, { reason: "body-is-not-json" }]);
    expect(logged).toEqual([]);
    expect(told(await ask("GET /notes/n1"))).toEqual([500, { reason: "something-broke" }]);
    expect(logged.join()).toContain("hunter2");
    expect(logged.join()).toMatch(/nestjs-server\.spec\.ts/);
  });

  it.each([2, 0, false, "", "<b>hi</b>", null, []])("answers %j as JSON, so that the client of the contract can read it", async (value) => {
    const answer = await (await asking({ module: notes({ show: async () => accept(value) as never }) }))("GET /notes/n1");
    expect([answer.status, answer.headers["content-type"], answer.body]).toEqual([200, "application/json; charset=utf-8", value]);
  });

  it("reads a body as JSON, whatever type it claims", async () => {
    const ask = await asking();
    for (const type of ["text/plain", "application/x-www-form-urlencoded", "application/json"]) {
      expect((await ask("POST /notes", { body: '{"words":"hi"}', headers: { "content-type": type } })).status).toBe(201);
    }
  });

  it.each(["?page=", "?page=1&page=2", "?page[]=1", ""])("refuses the page of %s, and never takes it for 0", async (query) => {
    expect((await (await asking())(`GET /notes${query}`)).status).toBe(422);
  });

  it("keeps null and a missing field apart", async () => {
    const ask = await asking();
    expect((await ask("POST /notes", { body: '{"words":"a","most":null}' })).body).toEqual({ writerId: "ann", words: "a", most: null, noteId: "n1" });
    expect((await ask("POST /notes", { body: '{"words":"a"}' })).body).not.toHaveProperty("most");
  });

  it("answers 500 for a refusal that the table does not have", async () => {
    const ask = await asking({ module: notes({ show: async () => reject("on-fire" as "note-is-unknown") }) });
    expect(told(await ask("GET /notes/n1"))).toEqual([500, { reason: "something-broke" }]);
  });

  it("answers an address or a body that makes no sense below 500", async () => {
    const ask = await asking();
    expect((await ask("GET /notes/%FF")).status).toBeLessThan(500);
    for (const body of ["[]", '"text"', "5", "null", ""]) expect([400, 422]).toContain((await ask("POST /notes", { body })).status);
    expect((await ask("POST /notes", { body: JSON.stringify({ words: "x".repeat(300_000) }) })).status).toBe(413);
    expect((await ask("GET /nothing")).status).toBe(404);
  });

  it("calls the function as a part of its module", async () => {
    class Counting {
      private readonly count = 7;
      async rules() {
        return { accepted: this.count === 7 };
      }
    }
    const app = await serverWith({ controllers: [endpointsOf<Pick<Notes, "rules">>("Counting", new Counting(), { rules: notesRoutes.rules })] });
    expect((await app.inject({ url: "/rules", headers: { authorization: "ann" } })).json()).toEqual({ accepted: true });
  });
});

describe("who asks", () => {
  it("closes every route that its table or @Public() does not open", async () => {
    const ask = await asking();
    const closed = ["POST /notes", "GET /notes/n1", "DELETE /notes/n1", "GET /rules", "POST /sign-out", "GET /inside"];
    for (const route of closed) expect([route, ...told(await ask(route, { as: null }))]).toEqual([route, 401, { reason: "not-signed-in" }]);
    for (const route of ["GET /notes?page=1", "GET /about", "GET /health"]) expect([route, (await ask(route, { as: null })).status]).toEqual([route, 200]);
  });

  it("stays closed when the sign-in itself breaks", async () => {
    const written = vi.fn();
    const ask = await asking({ module: notes({ write: written }), signIn: { signedInIdOf: async () => Promise.reject(new Error("no database")) } });
    expect(told(await ask("POST /notes", { body: '{"words":"hi"}' }))).toEqual([500, { reason: "something-broke" }]);
    expect(written).not.toHaveBeenCalled();
  });

  it("takes an empty id for nobody", async () => {
    const ask = await asking({ signIn: { signedInIdOf: async () => "" } });
    expect((await ask("GET /rules")).status).toBe(401);
  });

  it("finds one cookie among others, as it was sent", () => {
    const tokenIn = (cookie?: string) => cookieIn({ cookie }, "session");
    expect(["a=1; session=tok==; b=2", "session=tok"].map(tokenIn)).toEqual(["tok==", "tok"]);
    expect([undefined, "", "old-session=x", "session=", "sessions=x", "session"].map(tokenIn)).toEqual([null, null, null, null, null, null]);
  });

  it("asks who has the token in the cookie, and nobody without one", async () => {
    const personOf = vi.fn(async (token: string) => (token === "tok" ? "ann" : null));
    const { signedInIdOf } = byCookie("session", personOf);
    expect(await Promise.all(["session=tok", "session=old", "theme=dark", undefined].map((cookie) => signedInIdOf({ cookie })))).toEqual(["ann", null, null, null]);
    expect(personOf).toHaveBeenCalledTimes(2);
  });

  it("lets an ordinary controller see who asks and set a cookie", async () => {
    const answer = await (await asking())("POST /sign-out");
    expect(answer.body).toEqual({ writerId: "ann" });
    expect(answer.headers["set-cookie"]).toBe("session=; Max-Age=0; Path=/; HttpOnly");
  });
});

describe("an ordinary controller", () => {
  const bytes = { controllers: [endpointsOf<Notes>("Notes", notes(), notesRoutes), ByteController] };

  it("gets a file as it was sent, and a table does not take one for a body", async () => {
    const ask = await asking(bytes);
    const upload = { body: "--b\r\n\r\npicture\r\n--b--", headers: { "content-type": "multipart/form-data; boundary=b" } };
    expect(told(await ask("POST /pictures", upload))).toEqual([201, { bytes: upload.body.length }]);
    expect(told(await ask("POST /notes", upload))).toEqual([422, { reason: "words-are-missing" }]);
  });

  it("can check the signature of a body, because it gets the bytes as well", async () => {
    expect((await (await asking(bytes))("POST /hooks", { body: '{ "a":  1 }' })).body).toEqual({ sent: '{ "a":  1 }', read: { a: 1 } });
  });

  it("breaks off an answer that fails halfway, so that nobody takes it for whole", async () => {
    const app = await serverWith(bytes);
    await app.listen(0, "127.0.0.1");
    const { port } = app.getHttpServer().address() as AddressInfo;
    const answer = await fetch(`http://127.0.0.1:${port}/half`, { signal: AbortSignal.timeout(2_000) });
    await expect(answer.text()).rejects.toThrow("terminated");
    expect(logged.join()).toContain("the disk is gone");
  });

  it("cannot ask who is signed in where nobody has to be", async () => {
    expect(told(await (await asking(bytes))("GET /mine"))).toEqual([500, { reason: "something-broke" }]);
    expect(logged.join()).toMatch(/@SignedInId\(\).*@Public\(\)/);
  });
});

describe("the settings of the server", () => {
  it("refuses a change that another site asks for, unless its origin is trusted", async () => {
    const crossSite = { "sec-fetch-site": "cross-site", origin: "https://web.example" };
    const old = { host: "api.example", origin: "https://web.example" };
    const written = vi.fn(async () => accept({}));
    const strict = await asking({ module: notes({ write: written }) });
    for (const headers of [crossSite, old]) expect((await strict("POST /notes", { body: "{}", headers })).status).toBe(403);
    expect(written).not.toHaveBeenCalled();
    const trusting = await asking({ trustedOrigins: ["https://web.example"] });
    for (const headers of [crossSite, old]) expect((await trusting("POST /notes", { body: '{"words":"a"}', headers })).status).toBe(201);
  });

  it("lets no page of another site read an answer", async () => {
    const ask = await asking();
    const headers = { origin: "https://evil.example", "access-control-request-method": "POST" };
    for (const asked of ["GET /rules", "OPTIONS /notes"]) expect((await ask(asked, { headers })).headers["access-control-allow-origin"]).toBeUndefined();
  });

  it("sends security headers", async () => {
    expect((await (await asking())("GET /rules")).headers["x-content-type-options"]).toBe("nosniff");
  });

  it("does not start with two routes for one address", async () => {
    @Controller()
    class SameAddress {
      @Get("rules")
      again() {
        return {};
      }
    }
    await expect(serverWith({ controllers: [endpointsOf<Notes>("Notes", notes(), notesRoutes), SameAddress] })).rejects.toThrow();
  });

  it("does not start with a table that is wrong, and names every fault", () => {
    const wrong = { ...notesRoutes, show: { ...notesRoutes.show, route: "GET /notes/:id" as const } };
    expect(() => endpointsOf<Notes>("Notes", notes(), wrong)).toThrow(/^The routes of Notes are wrong\.\n- show: noteId comes from the path.*\n- show: nothing takes :id/);
  });

  it("says whether the system can work", async () => {
    expect(told(await (await asking())("GET /health", { as: null }))).toEqual([200, { status: "ok" }]);
    const sick = await asking({ isHealthy: async () => Promise.reject(new Error("db.internal refused")) });
    expect(told(await sick("GET /health", { as: null }))).toEqual([500, { reason: "something-broke" }]);
    expect(logged.join()).toContain("db.internal refused");
  });

  it("prefers a key exchange that a quantum computer cannot open when Node ends TLS itself", async () => {
    const folder = mkdtempSync(join(tmpdir(), "certificate-"));
    const [key, cert] = [join(folder, "key.pem"), join(folder, "cert.pem")];
    execFileSync("openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost", "-keyout", key, "-out", cert], { stdio: "ignore" });
    const app = await serverWith({ https: { key: readFileSync(key), cert: readFileSync(cert) } });
    rmSync(folder, { recursive: true });
    await app.listen(0, "127.0.0.1");
    const { port } = app.getHttpServer().address() as AddressInfo;
    /** What the two agreed on. Node has no name for X25519MLKEM768 here. */
    const agreed = (ecdhCurve?: string) =>
      new Promise<string>((resolve) => {
        const socket = connect({ port, host: "127.0.0.1", rejectUnauthorized: false, ...(ecdhCurve ? { ecdhCurve } : {}) }, () => {
          resolve((socket.getEphemeralKeyInfo() as { name?: string }).name ?? "unnamed");
          socket.destroy();
        });
        socket.on("error", () => resolve("refused"));
      });
    const offers = ["X25519", "prime256v1", "secp384r1", "X25519MLKEM768", undefined];
    const answers = [];
    for (const offer of offers) answers.push(await agreed(offer));
    expect(answers).toEqual(["refused", "refused", "secp384r1", answers[3], answers[3]]);
    expect(["refused", "secp384r1"]).not.toContain(answers[3]);
  });

  it("finishes a request in progress when it closes, and takes no new one", async () => {
    let finish = () => undefined as void;
    const started = new Promise<void>((resolve) => {
      finish = resolve;
    });
    let goOn = () => undefined as void;
    const app = await serverWith({ module: notes({ write: async () => (finish(), await new Promise<void>((resolve) => (goOn = resolve)), accept({ noteId: "n1" })) }) });
    await app.listen(0, "127.0.0.1");
    const { port } = app.getHttpServer().address() as AddressInfo;
    const ask = () =>
      new Promise<number | string | undefined>((resolve) => {
        const asked = askOver({ port, host: "127.0.0.1", method: "POST", path: "/notes", headers: { authorization: "ann" } }, (answer) => resolve(answer.resume().statusCode));
        asked.on("error", (error: NodeJS.ErrnoException) => resolve(error.code)).end('{"words":"a"}');
      });
    const inProgress = ask();
    await started;
    const closed = app.close();
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(await ask()).toBe("ECONNREFUSED");
    goOn();
    expect(await inProgress).toBe(201);
    await closed;
  });
});

describe("a running server", () => {
  const pause = (milliseconds: number) => new Promise<void>((resolve) => setTimeout(resolve, milliseconds));

  it("closes in order: the request in progress, the jobs, and last what they used", async () => {
    const ended: string[] = [];
    const write = async () => (await pause(120), ended.push("request"), accept({ noteId: "n1" }));
    const count = { name: "count", everyMilliseconds: 1, run: async () => (await pause(200), void ended.push("job")) };
    const { url, close } = await runServer(await serverWith({ module: notes({ write }) }), { jobs: [count], closeLast: async () => void ended.push("database") });
    expect(url).toMatch(/^http:\/\/localhost:\d+$/);
    const agent = new Agent({ keepAlive: true });
    const status = new Promise((resolve) => askOver(`${url}/notes`, { agent, method: "POST", headers: { authorization: "ann" } }, (answer) => resolve(answer.resume().statusCode)).end('{"words":"a"}'));
    await pause(50);
    const before = Date.now();
    await Promise.all([close(), close()]);
    expect([await status, ended]).toEqual([201, ["request", "job", "database"]]);
    expect(Date.now() - before).toBeLessThan(1_500);
    await expect(fetch(`${url}/health`)).rejects.toThrow();
  });

  it("listens where it is told to, and needs neither jobs nor something to close", async () => {
    const running = await runServer(await serverWith(), { host: "127.0.0.1" });
    expect(running.url).toMatch(/^http:\/\/127\.0\.0\.1:\d+$/);
    expect((await fetch(`${running.url}/health`)).status).toBe(200);
    await running.close();
  });
});

describe("jobs", () => {
  const pause = (milliseconds: number) => new Promise<void>((resolve) => setTimeout(resolve, milliseconds));

  it("start again after the last run has ended, also when that run failed, and never overlap", async () => {
    let [runs, atOnce, most] = [0, 0, 0];
    const run = async () => {
      runs += 1;
      atOnce += 1;
      most = Math.max(most, atOnce);
      await pause(5);
      atOnce -= 1;
      if (runs === 1) throw new Error("first run");
    };
    const jobs = startJobs([{ name: "count", everyMilliseconds: 1, run }]);
    await pause(80);
    await jobs.stop();
    const runsWhenStopped = runs;
    await pause(30);
    expect(runs).toBeGreaterThan(3);
    expect([most, atOnce, runs]).toEqual([1, 0, runsWhenStopped]);
    expect(logged.join()).toMatch(/count failed.*first run/);
  });

  it("log a job that throws before its first await, and go on", async () => {
    let runs = 0;
    const jobs = startJobs([{ name: "hasty", everyMilliseconds: 1, run: () => { runs += 1; throw new Error("at once"); } }]);
    await pause(20);
    await jobs.stop();
    expect(runs).toBeGreaterThan(1);
    expect(logged.join()).toContain("hasty failed");
  });

  it("do not wait for the next turn when they are stopped", async () => {
    const jobs = startJobs([{ name: "hourly", everyMilliseconds: 3_600_000, run: async () => undefined }]);
    await pause(5);
    const before = Date.now();
    await jobs.stop();
    expect(Date.now() - before).toBeLessThan(500);
    expect(logged).toEqual([]);
  });

  it("wait for the run in progress, and name a stuck job after the limit", async () => {
    let isDone = false;
    const jobs = startJobs([
      { name: "slow", everyMilliseconds: 1, run: async () => { await pause(30); isDone = true; } },
      { name: "stuck", everyMilliseconds: 1, run: () => new Promise(() => undefined) },
    ]);
    await jobs.stop(100);
    expect(isDone).toBe(true);
    expect(logged).toEqual([expect.stringMatching(/stopped without waiting for: stuck/)]);
  });

  it("run once each, also when one fails", async () => {
    const ran: string[] = [];
    await runOnce([{ name: "broken", everyMilliseconds: 1, run: async () => Promise.reject(new Error("no")) }, { name: "fine", everyMilliseconds: 1, run: async () => void ran.push("fine") }]);
    expect(ran).toEqual(["fine"]);
    expect(logged.join()).toContain("broken failed");
  });
});

describe("the end of the program", () => {
  async function exitCodeOf(stop: () => Promise<void>): Promise<unknown> {
    const before = process.listeners("SIGTERM");
    const exit = vi.spyOn(process, "exit").mockImplementation(() => undefined as never);
    try {
      stopOnSignal(stop, 50);
      process.emit("SIGTERM");
      process.emit("SIGINT");
      await vi.waitFor(() => expect(exit).toHaveBeenCalled());
      return exit.mock.calls[0]?.[0];
    } finally {
      for (const signal of ["SIGTERM", "SIGINT"] as const) for (const listener of process.listeners(signal)) if (!before.includes(listener as never)) process.off(signal, listener);
      exit.mockRestore();
    }
  }

  it("tells with the exit code whether stopping went well, and stops once", async () => {
    const stop = vi.fn(async () => undefined);
    expect(await exitCodeOf(stop)).toBe(0);
    expect(stop).toHaveBeenCalledOnce();
    expect(await exitCodeOf(async () => Promise.reject(new Error("no way")))).toBe(1);
    expect(logged.join()).toMatch(/stopping failed.*no way/);
  });

  it("comes even when a request, a stream or a transaction never ends", async () => {
    expect(await exitCodeOf(() => new Promise(() => undefined))).toBe(1);
    expect(logged.join()).toMatch(/stopping took longer than 50 ms/);
  });
});
