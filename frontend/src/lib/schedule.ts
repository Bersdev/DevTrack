/** Datas do cronograma semanal. Tudo em "AAAA-MM-DD", sem fuso: o dia é o dia da pessoa. */
import { toIsoDate } from "./format";

function parse(iso: string): Date {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function addDays(iso: string, days: number): string {
  const date = parse(iso);
  date.setDate(date.getDate() + days);
  return toIsoDate(date);
}

/** Segunda-feira da semana que contém o dia. */
export function mondayOf(iso: string): string {
  const weekday = (parse(iso).getDay() + 6) % 7; // segunda = 0
  return addDays(iso, -weekday);
}

export function shiftWeek(weekStart: string, delta: number): string {
  return addDays(weekStart, delta * 7);
}

const WEEKDAYS = ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"];

export function weekdayLabel(iso: string): string {
  return WEEKDAYS[parse(iso).getDay()];
}

function short(iso: string, withYear: boolean): string {
  return parse(iso)
    .toLocaleDateString("pt-BR", { day: "numeric", month: "short", ...(withYear ? { year: "numeric" } : {}) })
    .replace(/\./g, "")
    .replace(/ de /g, " ");
}

export function weekRangeLabel(start: string, end: string): string {
  const crossesYear = start.slice(0, 4) !== end.slice(0, 4);
  return `${short(start, crossesYear)} – ${short(end, crossesYear)}`;
}
