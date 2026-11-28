import type { Course, Video } from "./types";

export const NO_TECHNOLOGY = "Sem tecnologia";

export type CourseStatusFilter = "all" | "not_started" | "in_progress" | "completed";

/** Endereço do player embutido. Só aceita um ID de vídeo no formato do YouTube (11 caracteres). */
export function embedUrl(youtubeId: string): string | null {
  if (!/^[A-Za-z0-9_-]{11}$/.test(youtubeId)) return null;
  return `https://www.youtube-nocookie.com/embed/${youtubeId}?rel=0`;
}

/** Vídeos do curso em ordem de posição. */
export function sortVideos(videos: Video[]): Video[] {
  return [...videos].sort((a, b) => a.position - b.position || a.id - b.id);
}

export function neighbors(videos: Video[], id: number): { previous: Video | null; next: Video | null } {
  const sorted = sortVideos(videos);
  const index = sorted.findIndex((video) => video.id === id);
  if (index === -1) return { previous: null, next: null };
  return { previous: sorted[index - 1] ?? null, next: sorted[index + 1] ?? null };
}

export function technologyTabs(courses: Course[]): string[] {
  const names = new Set<string>();
  let hasNone = false;
  for (const course of courses) {
    if (course.technology) names.add(course.technology);
    else hasNone = true;
  }
  const sorted = [...names].sort((a, b) => a.localeCompare(b, "pt-BR"));
  return hasNone ? [...sorted, NO_TECHNOLOGY] : sorted;
}

function normalize(text: string): string {
  return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

export function courseProgressState(course: Course): Exclude<CourseStatusFilter, "all"> {
  if (course.total_videos > 0 && course.completed_videos >= course.total_videos) return "completed";
  if (course.completed_videos > 0) return "in_progress";
  return "not_started";
}

export function filterCourses(
  courses: Course[],
  filters: { technology: string | null; status: CourseStatusFilter; search: string },
): Course[] {
  const query = normalize(filters.search.trim());
  return courses.filter((course) => {
    if (filters.technology !== null) {
      const name = course.technology ?? NO_TECHNOLOGY;
      if (name !== filters.technology) return false;
    }
    if (filters.status !== "all" && courseProgressState(course) !== filters.status) return false;
    if (query && !normalize(`${course.title} ${course.technology ?? ""}`).includes(query)) return false;
    return true;
  });
}

export function videoStatusLabel(video: Video): string {
  if (video.completed_at) return "Concluído";
  if (video.last_position_seconds > 0) return "Em andamento";
  return "Não assistido";
}
