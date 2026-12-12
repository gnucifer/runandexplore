export const $ = (id) => document.getElementById(id);
export function element(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
export function button(label, fn) {
  const b = element("button", label);
  b.onclick = fn;
  return b;
}
