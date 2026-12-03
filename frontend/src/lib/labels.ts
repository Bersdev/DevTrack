import type {
  CalendarKind,
  CourseRole,
  CourseStatus,
  GoalKind,
  JobPriority,
  JobStatus,
  PhaseStatus,
  Pipeline,
  PipelineStatus,
  PostKind,
  PostStatus,
  Priority,
  ProjectStatus,
  TaskStatus,
} from "./types";

export const PRIORITY: Record<Priority, string> = { low: "Baixa", medium: "Média", high: "Alta" };

export const PROJECT_STATUS: Record<ProjectStatus, string> = {
  planning: "Planejamento",
  in_progress: "Em andamento",
  paused: "Pausado",
  completed: "Concluído",
  archived: "Arquivado",
};

export const TASK_STATUS: Record<TaskStatus, string> = {
  todo: "A fazer",
  in_progress: "Em andamento",
  done: "Concluído",
};

export const COURSE_STATUS: Record<CourseStatus, string> = {
  planned: "Planejado",
  in_progress: "Em andamento",
  completed: "Concluído",
};

export const GOAL_KIND: Record<GoalKind, string> = {
  weekly_study_hours: "Horas de estudo por semana",
  total_study_hours: "Horas de estudo no total",
  completed_projects: "Projetos concluídos",
  completed_courses: "Cursos concluídos",
  manual: "Acompanhamento manual",
};

export const EXPERIENCE: Record<string, string> = {
  beginner: "Iniciante",
  intermediate: "Intermediário",
  advanced: "Avançado",
};

export const COURSE_ROLE: Record<CourseRole, string> = { main: "Principal", complement: "Complemento", optional: "Opcional" };

export const PHASE_STATUS: Record<PhaseStatus, string> = { not_started: "Não iniciada", in_progress: "Em andamento", done: "Concluída" };

export const PIPELINE: Record<Pipeline, string> = {
  technology: "Tecnologias",
  book: "Livros",
  academic: "Acadêmica",
  free_study: "Estudo livre",
  project: "Projetos",
};

export const PIPELINE_STATUS: Record<PipelineStatus, string> = { planned: "Na fila", active: "Ativo", done: "Concluído" };

export const POST_KIND: Record<PostKind, string> = { project: "Projeto", short: "Curto" };

export const POST_STATUS: Record<PostStatus, string> = { planned: "Planejado", draft: "Rascunho", published: "Publicado" };

export const JOB_PRIORITY: Record<JobPriority, string> = {
  first: "Tentar primeiro",
  also: "Tentar também",
  later: "Mais para frente",
  watch: "Acompanhar",
};

export const JOB_STATUS: Record<JobStatus, string> = {
  not_applied: "Não me candidatei",
  applied: "Candidatura enviada",
  interview: "Entrevista",
  offer: "Proposta",
  rejected: "Não seguiu",
};

export const CALENDAR_KIND: Record<CalendarKind, string> = {
  phase: "Fase",
  pipeline: "Pipeline",
  post: "Post",
  task: "Tarefa",
  course_week: "Semana do curso",
};

export function options(labels: Record<string, string>): [string, string][] {
  return Object.entries(labels);
}
