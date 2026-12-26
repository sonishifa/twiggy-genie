import { profileDataCityValues } from "@/lib/api-types";
import type { Profile } from "@/lib/profile";
import { DietFields } from "./DietFields";
import { SelectField, TextField } from "./ui/Field";

const CITIES = profileDataCityValues.map((city) => ({
  value: city,
  label: city,
}));

export function ProfileFields({ profile }: { profile?: Profile }) {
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
      <DietFields diet={profile?.diet} allergens={profile?.allergens} />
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
