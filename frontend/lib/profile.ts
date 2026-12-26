import type { components } from "./api-types";

export type Profile = components["schemas"]["ProfileData"];
export type Diet = Profile["diet"];

export const DIET_LABELS: Record<Diet, string> = {
  veg: "Vegetarian",
  jain: "Jain",
  eggetarian: "Eggetarian",
  nonveg: "Non-vegetarian",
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

export function profileFromForm(form: FormData) {
  return {
    name: String(form.get("name")),
    address: String(form.get("address")),
    city: String(form.get("city")),
    budget: Number(form.get("budget")),
    ...dietFromForm(form),
  };
}
