const STAGES = {
  PLACED: "Placed",
  ACCEPTED: "Accepted",
  PREPARING: "Preparing",
  OUT_FOR_DELIVERY: "On the way",
  DELIVERED: "Delivered",
};

/** Narrow screens have room to name only the current stage. */
export function OrderStatus({ status }: { status: string }) {
  if (status === "CANCELLED")
    return <p className="font-semibold text-chilli">Cancelled</p>;

  const stages = Object.entries(STAGES);
  const current = stages.findIndex(([stage]) => stage === status);
  return (
    <ol className="grid grid-cols-5 gap-1.5 text-xs sm:text-sm">
      {stages.map(([stage, label], index) => (
        <li
          key={stage}
          aria-current={index === current ? "step" : undefined}
          className={`border-t-4 pt-1.5 ${index <= current ? "border-jamun" : "border-line text-muted"} ${index === current ? "font-semibold" : ""}`}
        >
          <span
            className={
              index === current ? "whitespace-nowrap" : "max-[24rem]:sr-only"
            }
          >
            {label}
          </span>
        </li>
      ))}
    </ol>
  );
}
