import { empty, readCart, totalOf } from "/lib/cart.js";

const main = document.querySelector("main");
main.innerHTML = `<h1>Checkout</h1><p>To pay ${totalOf(readCart())}</p><button>Place order</button><p role="status"></p>`;
main.querySelector("button").addEventListener("click", ({ target }) => {
  empty();
  target.remove();
  main.querySelector("[role=status]").textContent = "Order placed";
});
