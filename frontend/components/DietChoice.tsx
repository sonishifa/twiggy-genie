import { DIET_LABELS, type Diet } from "@/lib/profile";
import { OptionPill } from "./ui/OptionPill";

export function DietChoice({
  label = "What do you eat?",
  diet,
}: {
  label?: string;
  diet?: Diet | null;
}) {
  return (
    <fieldset>
      <legend className="mb-1.5 font-semibold">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {Object.entries(DIET_LABELS).map(([value, name]) => (
          <OptionPill
            key={value}
            type="radio"
            name="diet"
            value={value}
            label={name}
            defaultChecked={value === diet}
            required
          />
        ))}
      </div>
    </fieldset>
  );
}
