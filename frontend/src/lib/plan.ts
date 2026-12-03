import { addDays, mondayOf } from "./schedule";
import type { CalendarEvent, Job, JobPriority, JobStatus, Overview, Pipeline, PipelineItem } from "./types";

/** Mês no formato "AAAA-MM" deslocado `delta` meses. */
export function shiftMonth(month: string, delta: number): string {
  const [year, number] = month.split("-").map(Number);
  const index = year * 12 + (number - 1) + delta;
  return `${Math.floor(index / 12)}-${String((index % 12) + 1).padStart(2, "0")}`;
}

export function monthTitle(month: string): string {
  const [year, number] = month.split("-").map(Number);
  return new Date(year, number - 1, 1).toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
}

/** Semanas (segunda a domingo) que cobrem o mês, com os dias vizinhos completando as pontas. */
export function monthGrid(month: string): string[][] {
  const first = `${month}-01`;
  const last = addDays(`${shiftMonth(month, 1)}-01`, -1);
  const weeks: string[][] = [];
  for (let start = mondayOf(first); start <= last; start = addDays(start, 7)) {
    weeks.push(Array.from({ length: 7 }, (_, offset) => addDays(start, offset)));
  }
  return weeks;
}

/** Eventos que ocupam o dia (datas ISO se comparam como texto). */
export function eventsOn(events: CalendarEvent[], day: string): CalendarEvent[] {
  return events.filter((event) => event.start <= day && day <= event.end);
}

const PRIORITY_ORDER: JobPriority[] = ["first", "also", "later", "watch"];

export type JobSort = "priority" | "company" | "status_date";

export function sortJobs(jobs: Job[], by: JobSort): Job[] {
  const byCompany = (a: Job, b: Job) => a.company.localeCompare(b.company, "pt-BR", { sensitivity: "base" });
  const sorted = [...jobs];
  if (by === "priority") sorted.sort((a, b) => PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority) || byCompany(a, b));
  if (by === "company") sorted.sort(byCompany);
  // Mais recentes primeiro; vagas sem data no fim.
  if (by === "status_date") sorted.sort((a, b) => (b.status_date ?? "").localeCompare(a.status_date ?? "") || byCompany(a, b));
  return sorted;
}

function plain(text: string): string {
  return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

export function filterJobs(jobs: Job[], filter: { status?: JobStatus | ""; priority?: JobPriority | ""; text?: string }): Job[] {
  const needle = plain(filter.text?.trim() ?? "");
  return jobs.filter(
    (job) =>
      (!filter.status || job.status === filter.status) &&
      (!filter.priority || job.priority === filter.priority) &&
      (!needle || plain(`${job.company} ${job.role}`).includes(needle)),
  );
}

export const PIPELINES: Pipeline[] = ["technology", "book", "academic", "free_study", "project"];
const STATUS_ORDER = { active: 0, planned: 1, done: 2 };

/** Quadro dos pipelines: em cada coluna, o ativo, depois a fila pela posição e os concluídos no fim. */
export function boardByPipeline(items: PipelineItem[]): Record<Pipeline, PipelineItem[]> {
  const board = Object.fromEntries(PIPELINES.map((pipeline) => [pipeline, [] as PipelineItem[]])) as Record<Pipeline, PipelineItem[]>;
  for (const item of items) board[item.pipeline].push(item);
  for (const column of Object.values(board)) {
    column.sort((a, b) => STATUS_ORDER[a.status] - STATUS_ORDER[b.status] || a.position - b.position || a.id - b.id);
  }
  return board;
}

export function overdueCount(overdue: Overview["overdue"]): number {
  return Object.values(overdue).reduce((total, list) => total + list.length, 0);
}

/** Número de cada livro na ordem de leitura (1, 2, 3...), pela posição, incluindo os já lidos. */
export function readingOrder(items: PipelineItem[]): Map<number, number> {
  const books = items.filter((item) => item.pipeline === "book").sort((a, b) => a.position - b.position || a.id - b.id);
  return new Map(books.map((book, index) => [book.id, index + 1]));
}
