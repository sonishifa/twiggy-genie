type QuantityStepperProps = {
  name: string;
  quantity: number;
  isBusy: boolean;
  onChange: (quantity: number) => void;
};

export function QuantityStepper({
  name,
  quantity,
  isBusy,
  onChange,
}: QuantityStepperProps) {
  return (
    <div className="flex shrink-0 items-center rounded-full border border-line">
      <button
        className="size-11"
        aria-label={`One less ${name}`}
        disabled={isBusy}
        onClick={() => onChange(quantity - 1)}
      >
        −
      </button>
      <span className="min-w-6 text-center font-semibold">{quantity}</span>
      <button
        className="size-11"
        aria-label={`One more ${name}`}
        disabled={isBusy}
        onClick={() => onChange(quantity + 1)}
      >
        +
      </button>
    </div>
  );
}
