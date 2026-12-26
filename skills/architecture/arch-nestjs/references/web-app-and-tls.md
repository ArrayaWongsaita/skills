# A web app on another address

Do not turn on CORS for it. `cors: { origin: true, credentials: true }` lets the pages of other sites read answers and act as the person who is signed in, wherever the browser sends the cookie along.

- **The web app passes requests on** (a proxy, a rewrite, a call from its server): the browser never asks this server, so CORS is not needed. Put the address of the web app into the `trustedOrigins` of `createServer`: the start file reads it from an environment variable, such as `WEB_APP`, and hands it to the function that runs the program.
- **The browser itself has to call this server:** `app.enableCors({ origin: [the exact addresses], credentials: true })`, and the same addresses in `trustedOrigins`. This works only when both are under one domain, such as `app.shop.example` and `api.shop.example`: a browser does not send a `SameSite=Lax` cookie with a call from another site. For any other address take the first way. Never change the cookie to `SameSite=None`.

# TLS

**When this program ends TLS itself,** give `createServer` the `https` key and certificate. A client that knows `X25519MLKEM768`, as current browsers do, then gets a key exchange that a quantum computer cannot open. Older ones fall back to P-384, which it could open later. Behind a proxy or a platform this is their setting; say so in the report.
