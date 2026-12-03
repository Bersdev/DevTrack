import { describe, expect, it } from "vitest";
import { boardByPipeline, eventsOn, filterJobs, monthGrid, monthTitle, overdueCount, readingOrder, shiftMonth, sortJobs } from "./plan";
import type { CalendarEvent, Job, Overview, PipelineItem } from "./types";

function job(fields: Partial<Job>): Job {
  return { id: 1, company: "A", role: "Estágio", priority: "also", url: null, min_semester: null, status: "not_applied", status_date: null, notes: null, archived: false, ...fields };
}

function item(fields: Partial<PipelineItem>): PipelineItem {
  return { id: 1, pipeline: "book", title: "Livro", status: "planned", start_date: null, end_date: null, deliverable: null, notes: null, phase_id: null, position: 0, archived: false, ...fields };
}

describe("calendário mensal", () => {
  it("monta semanas de segunda a domingo cobrindo o mês inteiro", () => {
    const grade = monthGrid("2027-01");
    expect(grade[0][0]).toBe("2026-12-28"); // 1º de janeiro de 2027 é sexta
    expect(grade[0][4]).toBe("2027-01-01");
    expect(grade.at(-1)!.at(-1)).toBe("2027-01-31"); // 31 é domingo: não sobra semana
    expect(grade.every((semana) => semana.length === 7)).toBe(true);
    expect(grade).toHaveLength(5);
  });

  it("escreve o mês por extenso com o ano", () => {
    expect(monthTitle("2027-01")).toBe("janeiro de 2027");
  });

  it("avança e volta meses atravessando o ano", () => {
    expect(shiftMonth("2027-01", -1)).toBe("2026-12");
    expect(shiftMonth("2026-12", 1)).toBe("2027-01");
  });

  it("um evento de vários dias aparece em cada dia do período", () => {
    const eventos: CalendarEvent[] = [
      { kind: "phase", id: 1, title: "Fase", start: "2027-01-05", end: "2027-01-07", done: false },
      { kind: "task", id: 2, title: "Tarefa", start: "2027-01-07", end: "2027-01-07", done: false },
    ];
    expect(eventsOn(eventos, "2027-01-04")).toEqual([]);
    expect(eventsOn(eventos, "2027-01-06").map((e) => e.title)).toEqual(["Fase"]);
    expect(eventsOn(eventos, "2027-01-07").map((e) => e.title)).toEqual(["Fase", "Tarefa"]);
  });
});

describe("vagas", () => {
  const vagas = [
    job({ id: 1, company: "Beta", priority: "later", status: "applied", status_date: "2026-11-01" }),
    job({ id: 2, company: "alfa", priority: "first", status: "not_applied" }),
    job({ id: 3, company: "Gama", priority: "first", status: "interview", status_date: "2026-11-20" }),
  ];

  it("ordena por prioridade (e empresa no empate), empresa ou data do status", () => {
    expect(sortJobs(vagas, "priority").map((v) => v.id)).toEqual([2, 3, 1]);
    expect(sortJobs(vagas, "company").map((v) => v.id)).toEqual([2, 1, 3]);
    // Mais recentes primeiro; sem data vai para o fim.
    expect(sortJobs(vagas, "status_date").map((v) => v.id)).toEqual([3, 1, 2]);
  });

  it("filtra por status, prioridade e texto, sem diferenciar acentos", () => {
    expect(filterJobs(vagas, { status: "applied" }).map((v) => v.id)).toEqual([1]);
    expect(filterJobs(vagas, { priority: "first" }).map((v) => v.id)).toEqual([2, 3]);
    expect(filterJobs([job({ company: "Ítaú" })], { text: "itau" })).toHaveLength(1);
    expect(filterJobs(vagas, {})).toHaveLength(3);
  });
});

describe("pipelines", () => {
  it("separa por pipeline: ativo primeiro, depois planejados pela posição e concluídos no fim", () => {
    const quadro = boardByPipeline([
      item({ id: 1, status: "done", position: 0 }),
      item({ id: 2, status: "planned", position: 2 }),
      item({ id: 3, status: "active", position: 3 }),
      item({ id: 4, status: "planned", position: 1 }),
      item({ id: 5, pipeline: "academic" }),
    ]);
    expect(quadro.book.map((i) => i.id)).toEqual([3, 4, 2, 1]);
    expect(quadro.academic.map((i) => i.id)).toEqual([5]);
    expect(quadro.technology).toEqual([]);
  });
});

describe("Início", () => {
  it("soma todos os atrasados", () => {
    const atrasados: Overview["overdue"] = {
      tasks: [{ id: 1, title: "T", due_date: "2026-01-01" }],
      phases: [],
      pipeline: [],
      posts: [{ id: 1, title: "P", planned_date: "2026-01-01" }, { id: 2, title: "Q", planned_date: "2026-01-02" }],
      course_weeks: [],
    };
    expect(overdueCount(atrasados)).toBe(3);
  });
});

describe("ordem dos livros", () => {
  it("numera pela posição, contando os concluídos e ignorando outros pipelines", () => {
    const ordem = readingOrder([
      item({ id: 10, position: 2 }),
      item({ id: 11, position: 0, status: "done" }),
      item({ id: 12, position: 1, status: "active" }),
      item({ id: 13, position: 5, pipeline: "technology" }),
    ]);
    expect(ordem.get(11)).toBe(1);
    expect(ordem.get(12)).toBe(2);
    expect(ordem.get(10)).toBe(3);
    expect(ordem.has(13)).toBe(false);
  });
});
