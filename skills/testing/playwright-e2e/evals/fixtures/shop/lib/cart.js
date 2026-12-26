export const products = [
  { id: "tea", name: "Tea", price: 50 },
  { id: "coffee", name: "Coffee", price: 80 },
  { id: "milk", name: "Milk", price: 40 },
];

export const readCart = () => JSON.parse(localStorage.getItem("cart") ?? "{}");
const writeCart = (cart) => localStorage.setItem("cart", JSON.stringify(cart));

export function add(id) {
  const cart = readCart();
  writeCart({ ...cart, [id]: (cart[id] ?? 0) + 1 });
}

export function remove(id) {
  const { [id]: _, ...rest } = readCart();
  writeCart(rest);
}

export const empty = () => localStorage.removeItem("cart");

export const linesOf = (cart) => products.filter(({ id }) => cart[id]).map((product) => ({ ...product, count: cart[product.id] }));

export const totalOf = (cart) => linesOf(cart).reduce((sum, { price, count }) => sum + price * count, 0);
