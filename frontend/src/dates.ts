export const DAY_MS = 86_400_000;

export function startOfDay(d: Date): number {
  const c = new Date(d);
  c.setHours(0, 0, 0, 0);
  return c.getTime();
}

export function dayLabel(dayStart: number): string {
  const diff = Math.round((dayStart - startOfDay(new Date())) / DAY_MS);
  if (diff === 0) return "Today";
  if (diff === 1) return "Tomorrow";
  return new Date(dayStart).toLocaleDateString([], { weekday: "long", month: "short", day: "numeric" });
}
