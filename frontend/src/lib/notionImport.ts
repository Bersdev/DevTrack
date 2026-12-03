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

/** Registros do plano: só a forma geral; os campos de cada um a API confere. */
export interface PackagePhase {
  key: string;
  number: string;
  name: string;
  start_date?: string | null;
  end_date?: string | null;
  status?: string;
}

export interface PackagePipelineItem {
  key: string;
  pipeline: string;
  title: string;
  status?: string;
  start_date?: string | null;
  end_date?: string | null;
  phase_key?: string | null;
}

export interface PackageHourTarget {
  key: string;
  activity: string;
  weekly_minutes: number;
  start_date?: string | null;
  end_date?: string | null;
}

export interface PackagePost {
  key: string;
  title: string;
  kind: string;
  status?: string;
  planned_date?: string | null;
  project?: string | null;
  phase_key?: string | null;
}

export interface PackageJob {
  key: string;
  company: string;
  role: string;
  priority?: string;
  status?: string;
}

export interface PackageGoal {
  title: string;
  target_value: number;
  due_date?: string | null;
}

export interface PackageProject {
  name: string;
  status?: string;
  phase_key?: string | null;
}

export interface NotionPackage {
  notes: PackageNote[];
  courses: PackageCourse[];
  checklists: PackageChecklist[];
  phases: PackagePhase[];
  pipeline: PackagePipelineItem[];
  hour_targets: PackageHourTarget[];
  posts: PackagePost[];
  jobs: PackageJob[];
  goals: PackageGoal[];
  projects: PackageProject[];
}

const LISTS = ["notes", "courses", "checklists", "phases", "pipeline", "hour_targets", "posts", "jobs", "goals", "projects"] as const;
const FORMAT_ERROR = "O JSON não tem o formato do pacote do Notion (notes, courses, checklists, phases...).";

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
  const entries = LISTS.map((name) => [name, raw[name] ?? []] as const);
  if (!entries.every(([, list]) => Array.isArray(list))) return { pkg: null, counts: null, error: FORMAT_ERROR };
  const pkg = Object.fromEntries(entries) as unknown as NotionPackage;
  const counts: ImportCounts = {
    notes: pkg.notes.length,
    courses: pkg.courses.length,
    weeks: pkg.courses.reduce((total, course) => total + (Array.isArray(course?.weeks) ? course.weeks.length : 0), 0),
    checklist: pkg.checklists.length,
    phases: pkg.phases.length,
    pipeline: pkg.pipeline.length,
    hour_targets: pkg.hour_targets.length,
    posts: pkg.posts.length,
    jobs: pkg.jobs.length,
    goals: pkg.goals.length,
    projects: pkg.projects.length,
  };
  return { pkg, counts, error: null };
}
