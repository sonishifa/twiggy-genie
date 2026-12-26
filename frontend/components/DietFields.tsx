import { dietValues } from "@/lib/api-types";
import { ALLERGEN_LABELS, DIET_LABELS, type Diet } from "@/lib/profile";
import { SelectField, TextField } from "./ui/Field";

const DIETS = dietValues.map((diet) => ({
  value: diet,
  label: DIET_LABELS[diet],
}));

export function DietFields({
  diet,
  allergens = [],
}: {
  diet?: Diet;
  allergens?: string[];
}) {
  const others = allergens.filter((allergen) => !(allergen in ALLERGEN_LABELS));

  return (
    <>
      <SelectField
        label="Diet"
        name="diet"
        defaultValue={diet}
        options={DIETS}
      />
      <fieldset>
        <legend className="mb-1.5 font-semibold">Allergies</legend>
        <div className="flex flex-wrap gap-2">
          {Object.entries(ALLERGEN_LABELS).map(([allergen, label]) => (
            <label
              key={allergen}
              className="flex min-h-11 cursor-pointer items-center gap-2 rounded-full border border-line px-4 has-checked:border-leaf has-checked:bg-mist has-checked:font-semibold"
            >
              <input
                type="checkbox"
                name="allergens"
                value={allergen}
                defaultChecked={allergens.includes(allergen)}
                className="size-4 accent-leaf"
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
      <TextField
        label="Other allergies"
        name="otherAllergens"
        defaultValue={others.join(", ")}
        placeholder="fish, sesame"
        hint="Menus don't label these, so we can only check dish names."
      />
    </>
  );
}
