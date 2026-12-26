import type { ComponentProps } from "react";

type OptionPillProps = Omit<ComponentProps<"input">, "type"> & {
  type: "radio" | "checkbox";
  label: string;
};

export function OptionPill({ label, ...input }: OptionPillProps) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-2 rounded-full border border-line bg-card px-4 has-checked:border-jamun has-checked:bg-mist has-checked:font-semibold">
      <input {...input} className="size-4 accent-jamun" />
      {label}
    </label>
  );
}
