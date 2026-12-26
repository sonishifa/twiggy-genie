import type { components } from "./api-types";

/** The location and diet are empty until the first order. */
export type SavedProfile = components["schemas"]["SavedProfile"];
export type Diet = components["schemas"]["Diet"];

export const DIET_LABELS: Record<Diet, string> = {
  veg: "Veg",
  nonveg: "Non-veg",
  jain: "Jain",
  eggetarian: "Egg + veg",
};

export const ALLERGEN_LABELS: Record<string, string> = {
  peanut: "Peanuts",
  tree_nut: "Tree nuts",
  dairy: "Dairy",
  gluten: "Gluten",
  soy: "Soy",
  egg: "Eggs",
  shellfish: "Shellfish",
};

export function isComplete({ diet, city }: SavedProfile) {
  return diet !== null && city !== null;
}

export function dietFromForm(form: FormData) {
  const otherAllergens = String(form.get("otherAllergens"))
    .split(",")
    .map((allergen) => allergen.trim())
    .filter(Boolean);
  return {
    diet: String(form.get("diet")),
    allergens: [...form.getAll("allergens").map(String), ...otherAllergens],
  };
}

/** Without a pin, the server uses the middle of the city. */
function pinFromForm(form: FormData) {
  if (!form.has("lat")) return {};
  return { lat: Number(form.get("lat")), lng: Number(form.get("lng")) };
}

export function profileFromForm(form: FormData) {
  return {
    name: String(form.get("name")),
    address: String(form.get("address")),
    city: String(form.get("city")),
    ...pinFromForm(form),
    budget: Number(form.get("budget")) || null,
    ...dietFromForm(form),
  };
}
