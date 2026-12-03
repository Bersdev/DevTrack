export type Priority = "low" | "medium" | "high";

/** Plano proposto pela IA a partir de um CSV (rota /imports/analyze). */
export interface ImportPlan {
  roadmap: {
    title: string;
    technology: string | null;
    description: string | null;
    stages: { title: string; items: { title: string; url: string | null; notes: string | null }[] }[];
  } | null;
  goals: { title: string; description: string | null; kind: GoalKind; target_value: number; due_date: string | null }[];
  projects: { name: string; description: string | null; objective: string | null; technologies: string[]; due_date: string | null }[];
  tasks: {
    title: string;
    description: string | null;
    priority: Priority;
    due_date: string | null;
    project: string | null;
    technology: string | null;
  }[];
}

export interface ImportResult {
  learning_path_id: number | null;
  goals: number;
  projects: number;
  tasks: number;
}
export type ProjectStatus = "planning" | "in_progress" | "paused" | "completed" | "archived";
export type TaskStatus = "todo" | "in_progress" | "done";
export type CourseStatus = "planned" | "in_progress" | "completed";
export type CourseRole = "main" | "complement" | "optional";
export type GoalKind = "weekly_study_hours" | "total_study_hours" | "completed_projects" | "completed_courses" | "manual";

export interface User {
  id: number;
  name: string;
  email: string;
  bio: string | null;
  avatar_url: string | null;
  career_goal: string | null;
  experience_level: "beginner" | "intermediate" | "advanced" | null;
  timezone: string;
  created_at: string;
  interests: string[];
}

export interface Settings {
  theme: "dark" | "light" | "system";
  default_task_view: "list" | "kanban";
  email_notifications: boolean;
}

export interface StudySession {
  id: number;
  study_date: string;
  duration_minutes: number;
  technology: string | null;
  activity: string | null;
  notes: string | null;
  journal_entry_id: number | null;
  created_at: string;
}

export interface JournalEntry {
  id: number;
  title: string;
  entry_date: string;
  description: string | null;
  duration_minutes: number | null;
  language: string | null;
  difficulties: string | null;
  errors: string | null;
  solutions: string | null;
  key_learnings: string | null;
  project_id: number | null;
  project_name: string | null;
  technologies: string[];
  tags: string[];
  categories: string[];
}

export interface CalendarDay {
  date: string;
  count: number;
}

export interface Technology {
  id: number;
  name: string;
  study_minutes: number;
  journal_entries: number;
  projects: number;
}

export interface Task {
  id: number;
  title: string;
  description: string | null;
  category: string | null;
  priority: Priority;
  status: TaskStatus;
  due_date: string | null;
  project_id: number | null;
  project_name: string | null;
  technology: string | null;
  is_overdue: boolean;
  created_at: string;
  completed_at: string | null;
}

export interface Project {
  id: number;
  name: string;
  description: string | null;
  objective: string | null;
  image_url: string | null;
  status: ProjectStatus;
  priority: Priority;
  start_date: string | null;
  due_date: string | null;
  progress_percent: number;
  github_url: string | null;
  demo_url: string | null;
  learnings: string | null;
  requirements: string | null;
  phase_id: number | null;
  technologies: string[];
  completed_at: string | null;
}

export interface ProjectUpdate {
  id: number;
  kind: string;
  content: string;
  created_at: string;
}

export interface JournalSummary {
  id: number;
  title: string;
  entry_date: string;
  key_learnings: string | null;
}

export interface ProjectDetail extends Project {
  tasks: Task[];
  updates: ProjectUpdate[];
  journal_entries: JournalSummary[];
  posts: PostSummary[];
  tasks_total: number;
  tasks_done: number;
}

export interface Course {
  id: number;
  title: string;
  provider: string | null;
  url: string | null;
  status: CourseStatus;
  start_date: string | null;
  target_date: string | null;
  completed_at: string | null;
  technology: string | null;
  description: string | null;
  total_videos: number;
  completed_videos: number;
  total_minutes: number;
  completed_minutes: number;
  progress_percent: number;
  thumbnail_url: string | null;
  role: CourseRole | null;
  cost: string | null;
  language: string | null;
  hours: number | null;
  why_watch: string | null;
  phase_id: number | null;
}

export interface Video {
  id: number;
  course_id: number;
  youtube_id: string;
  title: string;
  duration_minutes: number;
  position: number;
  completed_at: string | null;
  last_position_seconds: number;
  last_watched_at: string | null;
  thumbnail_url: string;
}

export interface CourseDetail extends Course {
  videos: Video[];
}

export interface LibraryGroup {
  technology: string;
  courses: number;
  total_videos: number;
  completed_videos: number;
  total_minutes: number;
  completed_minutes: number;
  progress_percent: number;
}

export interface ContinueRead {
  course: Course;
  video: Video;
}

export interface LearningItem {
  id: number;
  title: string;
  url: string | null;
  notes: string | null;
  course_id: number | null;
  course_title: string | null;
  completed_at: string | null;
}

export interface LearningStage {
  id: number;
  title: string;
  items: LearningItem[];
}

export interface LearningPath {
  id: number;
  title: string;
  description: string | null;
  technology: string | null;
  start_date: string | null;
  target_date: string | null;
  total_items: number;
  completed_items: number;
  progress_percent: number;
}

export interface LearningPathDetail extends LearningPath {
  stages: LearningStage[];
}

export interface Goal {
  id: number;
  title: string;
  description: string | null;
  kind: GoalKind;
  target_value: number;
  manual_value: number;
  start_date: string | null;
  due_date: string | null;
  completed_at: string | null;
  current_value: number;
  progress_percent: number;
  is_reached: boolean;
}

export interface Activity {
  id: number;
  kind: string;
  title: string;
  entity_type: string | null;
  entity_id: number | null;
  occurred_at: string;
}

export interface DailyPoint {
  date: string;
  minutes: number;
}

export interface WeeklyPoint {
  week_start: string;
  minutes: number;
}

export interface MonthlyPoint {
  month: string;
  minutes: number;
}

export interface Dashboard {
  total_minutes: number;
  week_minutes: number;
  study_days: number;
  projects_in_progress: number;
  projects_completed: number;
  tasks_pending: number;
  current_goals: Goal[];
  recent_activity: Activity[];
  technologies: Technology[];
  daily_minutes: DailyPoint[];
  weekly_minutes: WeeklyPoint[];
  monthly_minutes: MonthlyPoint[];
  recent_learnings: JournalSummary[];
  xp: number;
  level: number;
  current_streak: number;
}

export interface Evolution {
  total_minutes: number;
  study_days: number;
  study_days_last_30: number;
  goals_completed: number;
  projects_completed: number;
  technologies_explored: number;
  weekly_minutes: WeeklyPoint[];
  monthly_minutes: MonthlyPoint[];
}

export interface Achievement {
  code: string;
  title: string;
  description: string;
  threshold: number;
  current: number;
  unlocked_at: string | null;
}

export interface Gamification {
  xp: number;
  level: number;
  level_start_xp: number;
  next_level_xp: number;
  current_streak: number;
  longest_streak: number;
  achievements: Achievement[];
  rules: { action: string; xp: string }[];
}

export interface ScheduleItem {
  id: number;
  date: string;
  kind: "video" | "map" | "free";
  title: string;
  planned_minutes: number;
  done: boolean;
  video_id: number | null;
  course_id: number | null;
  thumbnail_url: string | null;
  map_id: number | null;
  node_id: string | null;
}

export interface ScheduleDay {
  date: string;
  items: ScheduleItem[];
  planned_minutes: number;
  done_minutes: number;
  percent: number;
}

export interface ScheduleWeek {
  week_start: string;
  week_end: string;
  days: ScheduleDay[];
  planned_minutes: number;
  done_minutes: number;
  percent: number;
}

export interface Performance {
  days: number;
  videos: number;
  minutes: number;
  study_minutes: number;
  previous: { videos: number; minutes: number };
  by_technology: { technology: string; videos: number; minutes: number }[];
  daily: { date: string; videos: number; minutes: number }[];
}

export interface MapProgress {
  total: number;
  done: number;
  learning: number;
  skipped: number;
  percent: number;
}

export interface RoadmapMapSummary {
  id: number;
  title: string;
  source: "roadmapsh" | "phases" | "outline" | "csv" | "path";
  created_at: string;
  progress: MapProgress;
}

export interface RoadmapMapDetail extends RoadmapMapSummary {
  graph: import("./maps").MapGraph;
  nodes_state: { id: string; status: import("./maps").NodeStatus; notes: string | null }[];
}

export interface NoteSummary {
  id: number;
  title: string;
  icon: string | null;
  parent_id: number | null;
  position: number;
  archived: boolean;
  updated_at: string;
  snippet: string | null;
}

export interface Note extends NoteSummary {
  body: string;
  created_at: string;
}

export interface ChecklistItem {
  id: number;
  scope: string;
  text: string;
  done: boolean;
  position: number;
}

export type WeekStatus = "pending" | "in_progress" | "done";

export interface CourseWeek {
  id: number;
  course_id: number;
  label: string;
  position: number;
  study_date: string | null;
  status: WeekStatus;
  lecture_done: boolean;
  pset_done: boolean;
  reviewed: boolean;
  note_id: number | null;
}

export interface ImportCounts {
  notes: number;
  courses: number;
  weeks: number;
  checklist: number;
  phases: number;
  pipeline: number;
  hour_targets: number;
  posts: number;
  jobs: number;
  goals: number;
  projects: number;
}

export interface NotionImportResult {
  dry_run: boolean;
  created: ImportCounts;
  skipped: ImportCounts;
}

// ---------- plano (fases, pipelines, metas de horas), posts e vagas ----------

export type PhaseStatus = "not_started" | "in_progress" | "done";
export type Pipeline = "technology" | "book" | "academic" | "free_study" | "project";
export type PipelineStatus = "planned" | "active" | "done";

export interface Phase {
  id: number;
  number: string;
  name: string;
  start_date: string | null;
  end_date: string | null;
  duration_days: number | null;
  objective: string | null;
  deliverable: string | null;
  done_when: string | null;
  status: PhaseStatus;
  position: number;
}

export interface PipelineItem {
  id: number;
  pipeline: Pipeline;
  title: string;
  status: PipelineStatus;
  start_date: string | null;
  end_date: string | null;
  deliverable: string | null;
  notes: string | null;
  phase_id: number | null;
  position: number;
  archived: boolean;
}

export interface HourTarget {
  id: number;
  activity: string;
  weekly_minutes: number;
  start_date: string | null;
  end_date: string | null;
  position: number;
}

export interface HoursWeek {
  week_start: string;
  week_end: string;
  rows: { activity: string; target_minutes: number; logged_minutes: number }[];
  unassigned_minutes: number;
  total_target_minutes: number;
  total_logged_minutes: number;
}

export type PostKind = "project" | "short";
export type PostStatus = "planned" | "draft" | "published";

export interface Post {
  id: number;
  title: string;
  kind: PostKind;
  status: PostStatus;
  planned_date: string | null;
  url: string | null;
  body: string | null;
  project_id: number | null;
  phase_id: number | null;
  archived: boolean;
}

export interface PostSummary {
  id: number;
  title: string;
  status: PostStatus;
  planned_date: string | null;
}

export type JobPriority = "first" | "also" | "later" | "watch";
export type JobStatus = "not_applied" | "applied" | "interview" | "offer" | "rejected";

export interface Job {
  id: number;
  company: string;
  role: string;
  priority: JobPriority;
  url: string | null;
  min_semester: number | null;
  status: JobStatus;
  status_date: string | null;
  notes: string | null;
  archived: boolean;
}

export type CalendarKind = "phase" | "pipeline" | "post" | "task" | "course_week";

export interface CalendarEvent {
  kind: CalendarKind;
  id: number;
  title: string;
  start: string;
  end: string;
  done: boolean;
}

export interface Overview {
  today: string;
  goals: Goal[];
  today_plan: { items: ScheduleItem[]; planned_minutes: number; done_minutes: number; logged_minutes: number };
  week: { hours: HoursWeek; checklist: { items: ChecklistItem[]; done: number; total: number } };
  overdue: {
    tasks: { id: number; title: string; due_date: string }[];
    phases: { id: number; number: string; name: string; end_date: string }[];
    pipeline: { id: number; pipeline: Pipeline; title: string; end_date: string }[];
    posts: { id: number; title: string; planned_date: string }[];
    course_weeks: { id: number; label: string; course_id: number; course_title: string; study_date: string }[];
  };
  progress: { phases_done: number; phases_total: number; course_weeks_done: number; course_weeks_total: number };
}
