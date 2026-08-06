export function formatPrice(price: number): string {
  return `₹${price % 1 === 0 ? price.toFixed(0) : price.toFixed(2)}`;
}

export function formatTime(isoString: string): string {
  return new Date(isoString).toLocaleTimeString("en-IN", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
}

export function formatPickupWindow(pickupStart: string, pickupEnd: string): string {
  return `Pickup ${formatTime(pickupStart)}–${formatTime(pickupEnd)}`;
}

export function formatDateTime(isoString: string): string {
  return new Date(isoString).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
}

/** Minutes remaining until a given ISO datetime, or null if it's already passed. */
export function minutesUntil(isoString: string): number | null {
  const diffMs = new Date(isoString).getTime() - Date.now();
  if (diffMs <= 0) return null;
  return Math.round(diffMs / 60000);
}
