import type { ImportCounts, WeekStatus } from "./types";

export interface PackageNote {
  key: string;
  title: string;
  icon?: string | null;
  body?: string;
  parent_key?: string | null;
}

export interface PackageWeek {
  key: string;
  label: string;
  study_date?: string | null;
  status?: WeekStatus;
  lecture_done?: boolean;
  pset_done?: boolean;
  reviewed?: boolean;
  note_key?: string | null;
}

export interface PackageCourse {
  title: string;
  provider?: string | null;
  status?: string;
  weeks?: PackageWeek[];
}

export interface PackageChecklist {
  key: string;
  scope: string;
  text: string;
  done?: boolean;
}

export interface NotionPackage {
  notes: PackageNote[];
  courses: PackageCourse[];
  checklists: PackageChecklist[];
}

const FORMAT_ERROR = "O JSON não tem o formato do pacote do Notion (notes, courses, checklists).";

/**
 * Lê o arquivo gerado a partir do Notion. Só confere a forma geral; quem valida cada campo é a API.
 * O `dry_run` do arquivo é descartado: a tela decide se é conferência ou importação.
 */
export function parsePackage(text: string): { pkg: NotionPackage | null; counts: ImportCounts | null; error: string | null } {
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    return { pkg: null, counts: null, error: "O arquivo não é um JSON válido." };
  }
  if (typeof data !== "object" || data === null || Array.isArray(data)) return { pkg: null, counts: null, error: FORMAT_ERROR };
  const raw = data as Record<string, unknown>;
  const lists = ["notes", "courses", "checklists"].map((name) => raw[name] ?? []);
  if (!lists.every(Array.isArray)) return { pkg: null, counts: null, error: FORMAT_ERROR };
  const [notes, courses, checklists] = lists as [PackageNote[], PackageCourse[], PackageChecklist[]];
  const pkg = { notes, courses, checklists };
  const counts = {
    notes: notes.length,
    courses: courses.length,
    weeks: courses.reduce((total, course) => total + (Array.isArray(course?.weeks) ? course.weeks.length : 0), 0),
    checklist: checklists.length,
  };
  return { pkg, counts, error: null };
}
