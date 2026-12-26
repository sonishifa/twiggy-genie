import { type ComponentProps, type ReactNode, useId } from "react";

const CONTROL =
  "min-h-11 w-full rounded-lg border border-line bg-paper px-3 text-base";

type FieldProps = { label: string; hint?: string };
type ControlProps = {
  id: string;
  className: string;
  "aria-describedby"?: string;
};

function Field({
  label,
  hint,
  children,
}: FieldProps & { children: (control: ControlProps) => ReactNode }) {
  const id = useId();
  const hintId = hint && `${id}-hint`;
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="font-semibold">
        {label}
      </label>
      {children({ id, className: CONTROL, "aria-describedby": hintId })}
      {hint && (
        <p id={hintId} className="text-sm text-muted">
          {hint}
        </p>
      )}
    </div>
  );
}

export function TextField({
  label,
  hint,
  ...input
}: FieldProps & ComponentProps<"input">) {
  return (
    <Field label={label} hint={hint}>
      {(control) => <input {...control} {...input} />}
    </Field>
  );
}

export function SelectField({
  label,
  hint,
  options,
  placeholder,
  ...select
}: FieldProps &
  ComponentProps<"select"> & {
    options: { value: string; label: string }[];
    placeholder?: string;
  }) {
  return (
    <Field label={label} hint={hint}>
      {(control) => (
        <div className="relative">
          <select
            {...control}
            {...select}
            className={`${control.className} appearance-none pr-9`}
          >
            {placeholder && (
              <option value="" disabled>
                {placeholder}
              </option>
            )}
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <span
            aria-hidden
            className="pointer-events-none absolute top-2.5 right-3 text-muted"
          >
            ▾
          </span>
        </div>
      )}
    </Field>
  );
}
