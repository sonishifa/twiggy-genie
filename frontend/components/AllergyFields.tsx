import { ALLERGEN_LABELS } from "@/lib/profile";
import { TextField } from "./ui/Field";
import { OptionPill } from "./ui/OptionPill";

export function AllergyFields({ allergens = [] }: { allergens?: string[] }) {
  const others = allergens.filter((allergen) => !(allergen in ALLERGEN_LABELS));

  return (
    <>
      <fieldset>
        <legend className="mb-1.5 font-semibold">Allergies (optional)</legend>
        <div className="flex flex-wrap gap-2">
          {Object.entries(ALLERGEN_LABELS).map(([allergen, label]) => (
            <OptionPill
              key={allergen}
              type="checkbox"
              name="allergens"
              value={allergen}
              label={label}
              defaultChecked={allergens.includes(allergen)}
            />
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
