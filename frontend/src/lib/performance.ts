import type { BarPoint } from "../components/BarChart";
import { formatShortDate } from "./format";
import type { Performance } from "./types";

export const PERIODS = [7, 30, 90, 365] as const;

export function periodLabel(days: number): string {
  return days === 365 ? "1 ano" : `${days} dias`;
}

export function compareLabel(current: number, previous: number): { text: string; tone: "up" | "down" | "same" } | null {
  if (current === 0 && previous === 0) return null;
  if (current === previous) return { text: "Igual ao período anterior", tone: "same" };
  const diff = current - previous;
  return { text: `${diff > 0 ? "+" : "−"}${Math.abs(diff)} em relação ao período anterior`, tone: diff > 0 ? "up" : "down" };
}

/** Até 31 dias, uma barra por dia; acima disso, uma por semana (7 dias), somando os minutos. */
export function dailyPoints(daily: Performance["daily"], days: number): BarPoint[] {
  if (days <= 31) return daily.map((day) => ({ key: day.date, label: formatShortDate(day.date), minutes: day.minutes }));
  const points: BarPoint[] = [];
  for (let start = 0; start < daily.length; start += 7) {
    const chunk = daily.slice(start, start + 7);
    points.push({ key: chunk[0].date, label: formatShortDate(chunk[0].date), minutes: chunk.reduce((sum, day) => sum + day.minutes, 0) });
  }
  return points;
}
