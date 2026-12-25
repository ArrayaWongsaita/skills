import type { IncomingMessage } from "node:http";
import { Controller, Get, Logger, type Provider, type Type } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { NodeAdapter, type NestNodeApplication } from "@nestjs/platform-node";
import { FailureAnswers, onlySignedIn, Public, type SignIn } from "#shared/nestjs-responses";

export type ServerParts = {
  /** From `endpointsOf`, and ordinary controllers for what a route table cannot say. */
  readonly controllers: Type[];
  /** What ordinary controllers need, as `{ provide: TOKEN, useValue: … }`. */
  readonly providers?: Provider[];
  readonly signIn: SignIn;
  /** Throws when the system cannot work, such as without its database. `GET /health` asks it. */
  isHealthy(): Promise<void>;
  /** Web apps of ours that pass requests on to this server, such as "https://shop.example". */
  readonly trustedOrigins?: readonly string[];
  /** Only when this server ends TLS itself. Behind a proxy or a platform, that is their work. */
  readonly https?: { readonly key: Buffer; readonly cert: Buffer };
};

export async function createServer({ controllers, providers = [], signIn, isHealthy, trustedOrigins = [], https }: ServerParts): Promise<NestNodeApplication> {
  const adapter = new NodeAdapter();
  const system = { module: class SystemNestModule {}, controllers: [...controllers, healthCheck(isHealthy)], providers };
  const app = await NestFactory.create<NestNodeApplication>(system, adapter, {
    abortOnError: false,
    bodyParser: false,
    rawBody: true,
    routeConflictPolicy: { duplicate: "error", shadow: "error" },
    ...(https ? { httpsOptions: preferringPostQuantum(https) } : {}),
  });
  app.useSecurityHeaders();
  app.enableCsrfProtection({ trustedOrigins: [...trustedOrigins] });
  app.useBodyParser("json", { type: isNoUpload });
  app.useGlobalFilters(new FailureAnswers(adapter));
  app.useGlobalGuards(onlySignedIn(signIn));
  return app;
}

/** Every other body is read as JSON, whatever type it claims. */
function isNoUpload({ headers }: IncomingMessage): boolean {
  return !headers["content-type"]?.toLowerCase().startsWith("multipart/form-data");
}

/** A quantum computer cannot open what X25519MLKEM768 protects. P-384, which it could open later, is for clients that do not know it. */
function preferringPostQuantum<Certificate>(https: Certificate) {
  return { ...https, ecdhCurve: "X25519MLKEM768:secp384r1" };
}

function healthCheck(isHealthy: () => Promise<void>): Type {
  @Controller()
  class HealthController {
    @Public()
    @Get("health")
    async health() {
      await isHealthy();
      return { status: "ok" };
    }
  }
  return HealthController;
}

// --- From the first request to the last

export type Running = { readonly url: string; close(): Promise<void> };

type HowItRuns = {
  /** Without it, a port that is free. */
  readonly port?: number;
  /** Without it, every address of the machine, as a container needs it. */
  readonly host?: string;
  readonly jobs?: readonly Job[];
  /** Closes what requests and jobs use, such as the database. */
  closeLast?(): Promise<void>;
};

/** Listens and starts the jobs. `close` takes no new request, finishes those in progress, then the jobs, and only then calls `closeLast`. */
export async function runServer(server: NestNodeApplication, { port = 0, host, jobs = [], closeLast = async () => undefined }: HowItRuns): Promise<Running> {
  await (host === undefined ? server.listen(port) : server.listen(port, host));
  const running = startJobs(jobs);
  let closing: Promise<void> | undefined;
  async function closeAll(): Promise<void> {
    await server.close();
    await running.stop();
    await closeLast();
  }
  return { url: (await server.getUrl()).replace("[::1]", "localhost"), close: () => (closing ??= closeAll()) };
}

// --- Work without a request

export type Job = { readonly name: string; readonly everyMilliseconds: number; run(): Promise<void> };

/** Runs each job again some time after its last run has ended, so that a job never overlaps itself. */
export function startJobs(jobs: readonly Job[]) {
  const stopping = new AbortController();
  const busy = new Set<string>();
  const loops = jobs.map(async (job) => {
    while (!stopping.signal.aborted) {
      busy.add(job.name);
      await runOne(job);
      busy.delete(job.name);
      await wait(job.everyMilliseconds, stopping.signal);
    }
  });
  return {
    /** Waits for the runs in progress. A job that takes longer than the limit is named in the log and left behind. */
    async stop(mostMilliseconds = 10_000): Promise<void> {
      stopping.abort();
      const allEnded = new AbortController();
      await Promise.race([Promise.all(loops), wait(mostMilliseconds, allEnded.signal)]);
      allEnded.abort();
      if (busy.size > 0) new Logger("Jobs").error(`stopped without waiting for: ${[...busy].join(", ")}`);
    },
  };
}

/** One round of every job, for a platform where nothing runs between two requests. */
export async function runOnce(jobs: readonly Job[]): Promise<void> {
  await Promise.all(jobs.map(runOne));
}

async function runOne(job: Job): Promise<void> {
  try {
    await job.run();
  } catch (error) {
    new Logger("Jobs").error(`${job.name} failed`, error);
  }
}

function wait(milliseconds: number, ended: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    if (ended.aborted) return resolve();
    const timer = setTimeout(resolve, milliseconds);
    ended.addEventListener("abort", () => (clearTimeout(timer), resolve()), { once: true });
  });
}

// --- The end of the program

/**
 * Runs `stop` once when the platform or a person ends the program. The exit code says whether it went well.
 * After the limit the program ends anyway: a request, a stream or a transaction may never end.
 */
export function stopOnSignal(stop: () => Promise<void>, mostMilliseconds = 20_000): void {
  let isStopping = false;
  async function end(): Promise<void> {
    if (isStopping) return;
    isStopping = true;
    setTimeout(() => {
      new Logger("Stop").error(`stopping took longer than ${mostMilliseconds} ms`);
      process.exit(1);
    }, mostMilliseconds);
    try {
      await stop();
      process.exit(0);
    } catch (error) {
      new Logger("Stop").error("stopping failed", error);
      process.exit(1);
    }
  }
  for (const signal of ["SIGTERM", "SIGINT"] as const) process.on(signal, () => void end());
}
