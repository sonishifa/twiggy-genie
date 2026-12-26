import { type DeliveryStep, STEP_LABELS } from "@/lib/delivery";
import { Icon } from "../ui/Icon";

export function DeliverySteps({ current }: { current: DeliveryStep }) {
  const steps = Object.entries(STEP_LABELS);
  const reached = steps.findIndex(([step]) => step === current);
  return (
    <ol className="flex flex-col">
      {steps.map(([step, label], index) => (
        <li
          key={step}
          aria-current={index === reached ? "step" : undefined}
          className={`group flex gap-3 ${index === reached ? "text-lg font-bold" : index > reached ? "text-muted" : ""}`}
        >
          <span className="flex flex-col items-center">
            <span
              className={`grid size-7 place-items-center rounded-full ${index === reached ? "bg-mango" : index < reached ? "bg-jamun text-white" : "bg-mist"}`}
            >
              {index <= reached && <Icon name="check" className="size-4" />}
            </span>
            <span className="h-3 w-1 bg-mist group-last:hidden" />
          </span>
          {label}
        </li>
      ))}
    </ol>
  );
}
