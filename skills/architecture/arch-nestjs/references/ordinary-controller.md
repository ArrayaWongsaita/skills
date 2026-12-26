# An ordinary controller

For what a route table cannot say: a cookie, a file, a stream, a redirect or a webhook.

```typescript
// src/modules/accounts/presentation/nestjs/sign-out.controller.ts
import type { IncomingHttpHeaders } from "node:http";
import { Controller, Header, Headers, HttpCode, Inject, Post } from "@nestjs/common";
import { cookieIn } from "#shared/nestjs-responses";
import type { Accounts } from "../../accounts.public-api";

export const ACCOUNTS = Symbol("Accounts");

@Controller()
export class SignOutController {
  constructor(@Inject(ACCOUNTS) private readonly accounts: Accounts) {}

  @Post("sign-out")
  @HttpCode(204)
  @Header("set-cookie", "session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax")
  async signOut(@Headers() headers: IncomingHttpHeaders): Promise<void> {
    const token = cookieIn(headers, "session");
    if (token !== null) await this.accounts.end(token);
  }
}
```

The host puts it beside the tables, and gives it the module:

```typescript
controllers: [endpointsOf("Tickets", tickets, ticketsRoutes), SignOutController],
providers: [{ provide: ACCOUNTS, useValue: accounts }],
```

- It is closed like every other route; `@Public()` opens a method. `@SignedInId()` gives who asks, in a closed method only.
- A file that is uploaded (`multipart/form-data`) reaches the controller unread. `request.rawBody` has the bytes of every other body, for the signature of a webhook.
- Every parameter of a constructor has its `@Inject(TOKEN)`, because `emitDecoratorMetadata` is off.
- Its refusals go out with `refusalBody` and a `StatusByReason`, as the contract says.
