/** Sizes and styles of a dish, such as "Masala Dosa (Large)", share one drawing. */
export function dishArt(dishName: string) {
  const slug = dishName
    .replace(/ \(.*$/, "")
    .toLowerCase()
    .replaceAll(" ", "-");
  return `/dishes/${slug}.svg`;
}
