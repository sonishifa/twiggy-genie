import { expect, test } from "vitest";
import { profileFromForm } from "./profile";

test("reads ticked and typed allergens together", () => {
  const form = new FormData();
  const values = {
    name: "A",
    address: "B",
    city: "Pune",
    diet: "veg",
    budget: "450",
  };
  for (const [name, value] of Object.entries(values)) form.set(name, value);
  form.append("allergens", "peanut");
  form.append("allergens", "soy");
  form.set("otherAllergens", " fish, ,sesame ");

  expect(profileFromForm(form)).toEqual({
    ...values,
    budget: 450,
    allergens: ["peanut", "soy", "fish", "sesame"],
  });
});

test("an empty budget means no budget", () => {
  const form = new FormData();
  form.set("budget", "");
  expect(profileFromForm(form).budget).toBeNull();
});
