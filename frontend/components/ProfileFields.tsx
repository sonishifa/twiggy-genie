import { dietValues, profileDataCityValues } from "@/lib/api-types";
import { ALLERGEN_LABELS, DIET_LABELS, type Profile } from "@/lib/profile";
import { SelectField, TextField } from "./ui/Field";

const CITIES = profileDataCityValues.map((city) => ({
  value: city,
  label: city,
}));
const DIETS = dietValues.map((diet) => ({
  value: diet,
  label: DIET_LABELS[diet],
}));

export function ProfileFields({ profile }: { profile?: Profile }) {
  const allergens = profile?.allergens ?? [];
  const others = allergens.filter((allergen) => !(allergen in ALLERGEN_LABELS));

  return (
    <>
      <TextField
        label="Name"
        name="name"
        defaultValue={profile?.name}
        autoComplete="name"
        required
        maxLength={200}
      />
      <TextField
        label="Delivery address"
        name="address"
        defaultValue={profile?.address}
        autoComplete="street-address"
        required
        maxLength={200}
      />
      <SelectField
        label="City"
        name="city"
        defaultValue={profile?.city}
        options={CITIES}
        hint="You can order from restaurants in this city."
      />
      <SelectField
        label="Diet"
        name="diet"
        defaultValue={profile?.diet}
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
      <TextField
        label="Usual budget per order (₹)"
        name="budget"
        type="number"
        inputMode="numeric"
        defaultValue={profile?.budget ?? 500}
        min={1}
        max={100000}
        required
      />
    </>
  );
}
