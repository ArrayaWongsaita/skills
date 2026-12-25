import { applyDecorators, Catch, Controller, createParamDecorator, Delete, Get, HttpException, Logger, Patch, Post, Put, UseInterceptors } from "@nestjs/common";
import type { ArgumentsHost, CallHandler, CanActivate, ExceptionFilter, ExecutionContext, Type } from "@nestjs/common";
import { Reflector, type AbstractHttpAdapter } from "@nestjs/core";
import { map } from "rxjs";
import { answerTo, bodyIsNotJson, faultsOf, methodAndPath, notSignedIn, requestFrom, somethingBroke, type AnyRoute, type RoutesOf } from "#shared/http";

const methods = { GET: Get, POST: Post, PUT: Put, PATCH: Patch, DELETE: Delete };
const metadata = new Reflector();
const signedInIds = new WeakMap<object, string>();

// --- For the hosts and for ordinary controllers

/** Tells who a request belongs to, from its cookie or another header. null: nobody is signed in. */
export type SignIn = { signedInIdOf(headers: Headers): Promise<string | null> };
type Headers = Readonly<Record<string, string | string[] | undefined>>;

/** The usual sign-in: a cookie carries the token of a session. */
export function byCookie(name: string, personOf: (token: string) => Promise<string | null>): SignIn {
  return {
    async signedInIdOf(headers) {
      const token = cookieIn(headers, name);
      return token === null ? null : personOf(token);
    },
  };
}

/** The value as it was sent, or null when the cookie is missing or empty. */
export function cookieIn(headers: Headers, name: string): string | null {
  const cookies = String(headers["cookie"] ?? "").split(";").map((cookie) => cookie.trim());
  const found = cookies.find((cookie) => cookie.startsWith(`${name}=`));
  return found?.slice(name.length + 1) || null;
}

/** Opens a method of an ordinary controller to everyone. */
export const Public = Reflector.createDecorator<void, true>({ transform: () => true });

/** Who asks, as a parameter of an ordinary controller. */
export const SignedInId = createParamDecorator((_: unknown, context: ExecutionContext) => {
  const signedInId = signedInIdIn(context);
  if (signedInId === "") throw new Error("@SignedInId() does not go together with @Public(): nobody has to be signed in there");
  return signedInId;
});

/** Makes a controller from the route table of a module. A table with a fault throws, so the server does not start. */
export function endpointsOf<Module extends object>(name: string, module: Module, routes: RoutesOf<NoInfer<Module>>): Type {
  const table = routes as Readonly<Record<string, AnyRoute>>;
  const faults = faultsOf(table);
  if (faults.length > 0) throw new Error(`The routes of ${name} are wrong.\n${faults.map((fault) => `- ${fault}`).join("\n")}`);

  const Endpoints = { [name]: class {} }[name] as Type;
  for (const [asked, route] of Object.entries(table)) addEndpoint(Endpoints, asked, route, module as Askable);
  Controller()(Endpoints);
  return Endpoints;
}

// --- For nestjs-server.host.ts

/** Closes every route that is not open to everyone, and remembers who asks where no request can reach it. */
export function onlySignedIn(signIn: SignIn): CanActivate {
  return {
    async canActivate(context) {
      if (metadata.getAllAndOverride(Public, [context.getHandler(), context.getClass()])) return true;
      const request = context.switchToHttp().getRequest();
      const signedInId = await signIn.signedInIdOf(request.headers);
      if (!signedInId) throw new HttpException(notSignedIn, 401);
      signedInIds.set(request, signedInId);
      return true;
    },
  };
}

/** The one place for failures. The log gets the cause, the caller does not. */
@Catch()
export class FailureAnswers implements ExceptionFilter {
  private readonly log = new Logger("HTTP");

  constructor(private readonly server: AbstractHttpAdapter) {}

  catch(error: unknown, host: ArgumentsHost): void {
    const { status, body } = this.failureOf(error);
    this.server.reply(host.switchToHttp().getResponse(), body, status);
  }

  private failureOf(error: unknown) {
    if (error instanceof HttpException && error.cause instanceof SyntaxError) return { status: 400, body: bodyIsNotJson };
    if (error instanceof HttpException && error.getStatus() < 500) return { status: error.getStatus(), body: error.getResponse() };
    this.log.error(error);
    return { status: 500, body: somethingBroke };
  }
}

// --- How a row of the table becomes a method of a controller

type Askable = Readonly<Record<string, (request: unknown) => Promise<unknown>>>;

const RequestOf = createParamDecorator((route: AnyRoute, context: ExecutionContext) => {
  const { params, query, body } = context.switchToHttp().getRequest();
  return requestFrom(route, { signedInId: signedInIdIn(context), path: params, query, body });
});

function addEndpoint(Endpoints: Type, asked: string, route: AnyRoute, module: Askable): void {
  const { [asked]: endpoint } = { [asked]: (request: unknown) => module[asked]!(request) };
  Object.defineProperty(Endpoints.prototype, asked, { value: endpoint, writable: true, configurable: true });
  const [method, path] = methodAndPath(route);
  const openToEveryone = route.openTo === "everyone" ? [Public()] : [];
  RequestOf(route)(Endpoints.prototype, asked, 0);
  applyDecorators(methods[method](path), ...openToEveryone, UseInterceptors(answersOf(route)))(Endpoints.prototype, asked, Object.getOwnPropertyDescriptor(Endpoints.prototype, asked)!);
}

function answersOf(route: AnyRoute) {
  return {
    intercept: (context: ExecutionContext, next: CallHandler) =>
      next.handle().pipe(
        map((answer) => {
          const { status, body } = answerTo(route, answer);
          const response = context.switchToHttp().getResponse();
          response.statusCode = status;
          if (body === undefined) return undefined;
          // Why: NestJS sends a text, a number or null as plain text, which the client of a module cannot read.
          response.setHeader("content-type", "application/json; charset=utf-8");
          return JSON.stringify(body);
        }),
      ),
  };
}

function signedInIdIn(context: ExecutionContext): string {
  return signedInIds.get(context.switchToHttp().getRequest()) ?? "";
}
