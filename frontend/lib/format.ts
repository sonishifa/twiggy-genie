export const rupees = (amount: number) => `₹${amount.toLocaleString("en-IN")}`;

const TIME = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
  timeZone: "Asia/Kolkata",
});

export const formatTime = (iso: string) => TIME.format(new Date(iso));
