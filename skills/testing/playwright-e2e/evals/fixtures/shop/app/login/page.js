const main = document.querySelector("main");
main.innerHTML = `<h1>Sign in</h1><form><label>Name <input name="name"></label> <label>Password <input name="password" type="password"></label>
<button>Sign in</button></form><p role="alert"></p>`;
main.querySelector("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = JSON.stringify(Object.fromEntries(new FormData(event.target)));
  const answer = await fetch("/api/login", { method: "POST", body });
  if (!answer.ok) {
    main.querySelector("[role=alert]").textContent = "Wrong name or password";
    return;
  }
  location.assign(new URLSearchParams(location.search).get("next") ?? "/");
});
