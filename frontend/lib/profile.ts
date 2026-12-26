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

export function profileFromForm(form: FormData) {
  const text = (name: string) => String(form.get(name));
  const otherAllergens = text("otherAllergens")
    .split(",")
    .map((allergen) => allergen.trim())
    .filter(Boolean);
  return {
    name: text("name"),
    address: text("address"),
    city: text("city"),
    diet: text("diet"),
    allergens: [...form.getAll("allergens").map(String), ...otherAllergens],
    budget: Number(form.get("budget")),
  };
}
