import { profileDataCityValues } from "@/lib/api-types";
import type { SavedProfile } from "@/lib/profile";
import { SelectField, TextField } from "./ui/Field";

const CITIES = profileDataCityValues.map((city) => ({
  value: city,
  label: city,
}));

export function LocationFields({
  profile: { address, city },
  hint,
}: {
  profile: Pick<SavedProfile, "address" | "city">;
  hint?: string;
}) {
  return (
    <>
      <SelectField
        label="City"
        name="city"
        defaultValue={city ?? ""}
        placeholder="Choose a city"
        options={CITIES}
        hint={hint}
        required
      />
      <TextField
        label="Delivery address"
        name="address"
        defaultValue={address ?? ""}
        placeholder="House or hotel, street, area"
        autoComplete="street-address"
        required
        maxLength={200}
      />
    </>
  );
}
