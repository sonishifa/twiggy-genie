import dynamic from "next/dynamic";
import { profileDataCityValues } from "@/lib/api-types";
import { type Place, useLocation } from "@/lib/use-location";
import { secondaryButton } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { SelectField, TextField } from "../ui/Field";
import { Icon } from "../ui/Icon";

const PinMap = dynamic(() => import("./PinMap"), {
  ssr: false,
  loading: () => <div className="h-52 rounded-2xl bg-mist" />,
});
const CITIES = profileDataCityValues.map((city) => ({
  value: city,
  label: city,
}));

export function LocationFields({
  profile,
  hint,
}: {
  profile: Place;
  hint?: string;
}) {
  const location = useLocation(profile);
  const { address, city, lat, lng } = location.place;

  return (
    <>
      <button
        type="button"
        className={`${secondaryButton} gap-2`}
        disabled={location.isPending}
        onClick={location.useCurrentPosition}
      >
        <Icon name="target" />
        Use my current location
      </button>
      <ErrorMessage>{location.error}</ErrorMessage>
      <SelectField
        label="City"
        name="city"
        value={city ?? ""}
        onChange={(event) => location.chooseCity(event.target.value)}
        placeholder="Choose a city"
        options={CITIES}
        hint={hint}
        required
      />
      {lat !== null && lng !== null && (
        <div>
          <PinMap point={[lat, lng]} onMove={location.movePin} />
          <p className="mt-1.5 text-sm text-muted">
            Drag the pin or tap the map to mark your door.
          </p>
          <input type="hidden" name="lat" value={lat} />
          <input type="hidden" name="lng" value={lng} />
        </div>
      )}
      <TextField
        label="Delivery address"
        name="address"
        value={address ?? ""}
        onChange={(event) => location.setAddress(event.target.value)}
        placeholder="Flat or room, building, street"
        autoComplete="street-address"
        required
        maxLength={200}
      />
    </>
  );
}
