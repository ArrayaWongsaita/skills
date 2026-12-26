import { add, products } from "/lib/cart.js";

const main = document.querySelector("main");
main.innerHTML = `<h1>Products</h1><ul>${products.map(({ id, name, price }) =>
  `<li>${name} ${price} <button data-id="${id}">Add ${name}</button></li>`).join("")}</ul><p role="status"></p>`;
main.addEventListener("click", ({ target }) => {
  if (!target.dataset.id) return;
  add(target.dataset.id);
  main.querySelector("[role=status]").textContent = "Added";
});
