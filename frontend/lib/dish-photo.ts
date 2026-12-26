/** Sizes and styles of a dish, such as "Masala Dosa (Large)", share one photo. */
export function photoSlug(dishName: string) {
  return dishName
    .replace(/ \(.*$/, "")
    .toLowerCase()
    .replaceAll(" ", "-");
}
