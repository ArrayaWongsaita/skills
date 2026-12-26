import { linesOf, readCart, remove, totalOf } from "/lib/cart.js";

const main = document.querySelector("main");
function show() {
  const cart = readCart(), lines = linesOf(cart);
  main.innerHTML = lines.length
    ? `<h1>Cart</h1><ul>${lines.map(({ id, name, price, count }) =>
        `<li>${name} x${count} ${price * count} <button data-remove="${id}">Remove ${name}</button></li>`).join("")}</ul>
       <p>Total ${totalOf(cart)}</p><button data-checkout>Go to checkout</button>`
    : "<h1>Cart</h1><p>Your cart is empty</p>";
}
main.addEventListener("click", ({ target }) => {
  if (target.dataset.remove) {
    remove(target.dataset.remove);
    show();
  }
  if ("checkout" in target.dataset) location.assign("/checkout");
});
show();
