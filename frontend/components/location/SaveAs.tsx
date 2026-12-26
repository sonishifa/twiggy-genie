import { useState } from "react";
import { TextField } from "../ui/Field";
import { OptionPill } from "../ui/OptionPill";

const LABELS = ["Home", "Work", "Hotel"];
const OTHER = "Other";

/** Optionally keeps the address for next time, under the name "label". */
export function SaveAs() {
  const [choice, setChoice] = useState<string>();

  return (
    <>
      <fieldset>
        <legend className="mb-1.5 font-semibold">Save as (optional)</legend>
        <div className="flex flex-wrap gap-2">
          {[...LABELS, OTHER].map((label) => (
            <OptionPill
              key={label}
              type="checkbox"
              name={label === OTHER ? undefined : "label"}
              value={label}
              label={label}
              checked={choice === label}
              onChange={() => setChoice(choice === label ? undefined : label)}
            />
          ))}
        </div>
      </fieldset>
      {choice === OTHER && (
        <TextField
          label="Name of this place"
          name="label"
          placeholder="Gym, Nani's house"
          required
          maxLength={30}
        />
      )}
    </>
  );
}
