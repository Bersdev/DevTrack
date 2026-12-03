import { describe, expect, it } from "vitest";
import { embedUrl, filterCourses, neighbors, technologyTabs, videoStatusLabel } from "./library";
import type { Course, Video } from "./types";

function course(id: number, title: string, technology: string | null, completed = 0, total = 2): Course {
  return {
    id,
    title,
    provider: null,
    url: null,
    status: "planned",
    start_date: null,
    target_date: null,
    completed_at: null,
    technology,
    description: null,
    total_videos: total,
    completed_videos: completed,
    total_minutes: 0,
    completed_minutes: 0,
    progress_percent: total ? Math.round((completed / total) * 100) : 0,
    thumbnail_url: null,
    role: null,
    cost: null,
    language: null,
    hours: null,
    why_watch: null,
    phase_id: null,
  };
}

function video(id: number, position: number, done = false): Video {
  return {
    id,
    course_id: 1,
    youtube_id: "dQw4w9WgXcQ",
    title: `Aula ${id}`,
    duration_minutes: 10,
    position,
    completed_at: done ? "2026-11-27T10:00:00Z" : null,
    last_position_seconds: 0,
    last_watched_at: null,
    thumbnail_url: "",
  };
}

describe("embedUrl", () => {
  it("usa o domínio sem cookies e só aceita ID de 11 caracteres válidos", () => {
    expect(embedUrl("dQw4w9WgXcQ")).toBe("https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0");
    expect(embedUrl("curto")).toBeNull();
    expect(embedUrl("dQw4w9WgXcQ/../x")).toBeNull();
  });
});

describe("neighbors", () => {
  const list = [video(3, 2), video(1, 0), video(2, 1)];
  it("ordena por posição e devolve anterior e próximo", () => {
    expect(neighbors(list, 2)).toEqual({ previous: list[1], next: list[0] });
  });
  it("não há anterior no primeiro nem próximo no último", () => {
    expect(neighbors(list, 1).previous).toBeNull();
    expect(neighbors(list, 3).next).toBeNull();
  });
  it("vídeo desconhecido não tem vizinhos", () => {
    expect(neighbors(list, 99)).toEqual({ previous: null, next: null });
  });
});

describe("technologyTabs", () => {
  it("lista tecnologias únicas em ordem alfabética, com 'Sem tecnologia' no fim", () => {
    const courses = [course(1, "a", "Python"), course(2, "b", null), course(3, "c", "Git"), course(4, "d", "Python")];
    expect(technologyTabs(courses)).toEqual(["Git", "Python", "Sem tecnologia"]);
  });
});

describe("filterCourses", () => {
  const courses = [course(1, "Python do zero", "Python", 2), course(2, "Git e GitHub", "Git", 0), course(3, "Solto", null, 1)];
  it("filtra por tecnologia", () => {
    expect(filterCourses(courses, { technology: "Git", status: "all", search: "" }).map((c) => c.id)).toEqual([2]);
    expect(filterCourses(courses, { technology: "Sem tecnologia", status: "all", search: "" }).map((c) => c.id)).toEqual([3]);
  });
  it("filtra por status de progresso", () => {
    expect(filterCourses(courses, { technology: null, status: "completed", search: "" }).map((c) => c.id)).toEqual([1]);
    expect(filterCourses(courses, { technology: null, status: "not_started", search: "" }).map((c) => c.id)).toEqual([2]);
    expect(filterCourses(courses, { technology: null, status: "in_progress", search: "" }).map((c) => c.id)).toEqual([3]);
  });
  it("busca ignorando acentos e maiúsculas", () => {
    expect(filterCourses(courses, { technology: null, status: "all", search: "PYTHON" }).map((c) => c.id)).toEqual([1]);
    expect(filterCourses(courses, { technology: null, status: "all", search: "git e" }).map((c) => c.id)).toEqual([2]);
  });
});

describe("videoStatusLabel", () => {
  it("descreve o estado do vídeo", () => {
    expect(videoStatusLabel(video(1, 0, true))).toBe("Concluído");
    expect(videoStatusLabel({ ...video(1, 0), last_position_seconds: 30 })).toBe("Em andamento");
    expect(videoStatusLabel(video(1, 0))).toBe("Não assistido");
  });
});
