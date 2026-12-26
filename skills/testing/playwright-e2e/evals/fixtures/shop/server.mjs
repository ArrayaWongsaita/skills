// The shop: one page for each folder in app/. The cart lives in the browser, signing in sets a cookie.
import { createServer } from "node:http";
import { readFileSync } from "node:fs";

const pages = { "/": "products", "/cart": "cart", "/checkout": "checkout", "/login": "login" };
const page = (name) => `<!doctype html><html lang="en"><title>Shop</title><nav><a href="/">Products</a> <a href="/cart">Cart</a></nav>
<main></main><script type="module" src="/app/${name}/page.js"></script></html>`;

createServer((request, response) => {
  const url = new URL(request.url, "http://shop");
  const send = (status, type, body, headers = {}) => response.writeHead(status, { "content-type": type, ...headers }).end(body);
  if (url.pathname === "/api/login") {
    let text = "";
    request.on("data", (part) => (text += part));
    request.on("end", () => {
      const { name, password } = JSON.parse(text);
      if (name === "demo" && password === "1234") send(200, "application/json", "{}", { "set-cookie": "session=demo; Path=/" });
      else send(401, "application/json", "{}");
    });
  } else if (url.pathname === "/checkout" && !request.headers.cookie?.includes("session=")) {
    send(302, "text/plain", "", { location: "/login?next=/checkout" });
  } else if (pages[url.pathname]) send(200, "text/html", page(pages[url.pathname]));
  else if (/^\/(app|lib)\/[\w/]+\.js$/.test(url.pathname)) send(200, "text/javascript", readFileSync(`.${url.pathname}`));
  else send(404, "text/plain", "Not found");
}).listen(process.env.PORT ?? 3000);
