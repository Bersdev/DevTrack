import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { api, queryString } from "../lib/api";
import { PIPELINE } from "../lib/labels";
import type { Course, Goal, Job, LearningPath, NoteSummary, Phase, PipelineItem, Post, Project, Task } from "../lib/types";

interface Result {
  key: string;
  kind: string;
  title: string;
  detail: string | null;
  to: string;
}

/** Sem acentos e em minúsculas: "Programação" encontra "programacao". */
export function normalize(text: string): string {
  return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

export function searchResults(
  term: string,
  data: {
    notes?: NoteSummary[];
    projects?: Project[];
    paths?: LearningPath[];
    courses?: Course[];
    tasks?: Task[];
    goals?: Goal[];
    phases?: Phase[];
    pipeline?: PipelineItem[];
    posts?: Post[];
    jobs?: Job[];
  },
  limit = 8,
): Result[] {
  const needle = normalize(term.trim());
  if (!needle) return [];
  const matches = (...texts: (string | null | undefined)[]) => texts.some((text) => text && normalize(text).includes(needle));
  const all: Result[] = [
    // As páginas já vêm filtradas pela API, que procura também no texto e devolve o trecho.
    ...(data.notes ?? []).map((note) => ({ key: `n${note.id}`, kind: "Página", title: note.title, detail: note.snippet, to: `/caderno/${note.id}` })),
    ...(data.paths ?? [])
      .filter((path) => matches(path.title, path.technology, path.description))
      .map((path) => ({ key: `r${path.id}`, kind: "Roadmap", title: path.title, detail: path.technology, to: `/roadmaps/listas?trilha=${path.id}` })),
    ...(data.projects ?? [])
      .filter((project) => matches(project.name, project.description, ...project.technologies))
      .map((project) => ({ key: `p${project.id}`, kind: "Projeto", title: project.name, detail: project.technologies.join(", ") || null, to: `/projetos/${project.id}` })),
    ...(data.courses ?? [])
      .filter((course) => matches(course.title, course.provider))
      .map((course) => ({ key: `c${course.id}`, kind: "Curso", title: course.title, detail: course.provider, to: "/estudos" })),
    ...(data.tasks ?? [])
      .filter((task) => matches(task.title, task.technology, task.project_name))
      .map((task) => ({ key: `t${task.id}`, kind: "Tarefa", title: task.title, detail: task.project_name, to: "/tarefas" })),
    ...(data.goals ?? [])
      .filter((goal) => matches(goal.title, goal.description))
      .map((goal) => ({ key: `g${goal.id}`, kind: "Meta", title: goal.title, detail: null, to: "/metas" })),
    ...(data.phases ?? [])
      .filter((phase) => matches(phase.name, phase.number, phase.objective))
      .map((phase) => ({ key: `f${phase.id}`, kind: "Fase", title: `${phase.number} · ${phase.name}`, detail: null, to: "/plano" })),
    ...(data.pipeline ?? [])
      .filter((item) => matches(item.title, item.notes))
      .map((item) => ({ key: `i${item.id}`, kind: "Pipeline", title: item.title, detail: PIPELINE[item.pipeline], to: "/plano" })),
    ...(data.posts ?? [])
      .filter((post) => matches(post.title, post.body))
      .map((post) => ({ key: `s${post.id}`, kind: "Post", title: post.title, detail: null, to: "/posts" })),
    ...(data.jobs ?? [])
      .filter((job) => matches(job.company, job.role, job.notes))
      .map((job) => ({ key: `v${job.id}`, kind: "Vaga", title: `${job.company} · ${job.role}`, detail: null, to: "/vagas" })),
  ];
  return all.slice(0, limit);
}

/** Busca nos dados da própria pessoa: Caderno, roadmaps, projetos, cursos, tarefas, metas, fases, pipelines, posts e vagas. */
export function GlobalSearch() {
  const [term, setTerm] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const navigate = useNavigate();
  const listId = useId();
  const box = useRef<HTMLDivElement>(null);
  // Só busca os dados quando a pessoa usa o campo; depois disso, o cache do React Query responde.
  const enabled = open || term.length > 0;
  const projects = useQuery({ queryKey: ["projects"], queryFn: () => api.get<Project[]>("/projects"), enabled });
  const paths = useQuery({ queryKey: ["paths"], queryFn: () => api.get<LearningPath[]>("/learning-paths"), enabled });
  const courses = useQuery({ queryKey: ["courses"], queryFn: () => api.get<Course[]>("/courses"), enabled });
  const tasks = useQuery({ queryKey: ["tasks", "all"], queryFn: () => api.get<Task[]>("/tasks?view=all"), enabled });
  const goals = useQuery({ queryKey: ["goals"], queryFn: () => api.get<Goal[]>("/goals"), enabled });
  const phases = useQuery({ queryKey: ["phases"], queryFn: () => api.get<Phase[]>("/planning/phases"), enabled });
  const pipeline = useQuery({ queryKey: ["pipeline"], queryFn: () => api.get<PipelineItem[]>("/planning/pipeline"), enabled });
  const posts = useQuery({ queryKey: ["posts"], queryFn: () => api.get<Post[]>("/posts"), enabled });
  const jobs = useQuery({ queryKey: ["jobs"], queryFn: () => api.get<Job[]>("/jobs"), enabled });
  const needle = term.trim();
  const notes = useQuery({
    queryKey: ["notes", "search", needle],
    queryFn: () => api.get<NoteSummary[]>(`/notes${queryString({ q: needle })}`),
    enabled: needle.length > 0,
    placeholderData: (previous) => previous,
  });
  const results = useMemo(
    () =>
      searchResults(term, {
        notes: notes.data,
        projects: projects.data,
        paths: paths.data,
        courses: courses.data,
        tasks: tasks.data,
        goals: goals.data,
        phases: phases.data,
        pipeline: pipeline.data,
        posts: posts.data,
        jobs: jobs.data,
      }),
    [term, notes.data, projects.data, paths.data, courses.data, tasks.data, goals.data, phases.data, pipeline.data, posts.data, jobs.data],
  );

  useEffect(() => {
    const close = (event: MouseEvent) => {
      if (!box.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  // Atalho "/" foca a busca, como em terminais e no GitHub.
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.key === "/" && !/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) && !target.isContentEditable && input.current && input.current.offsetParent) {
        event.preventDefault();
        input.current.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  function go(result: Result) {
    setOpen(false);
    setTerm("");
    navigate(result.to);
  }

  const showList = open && term.trim().length > 0;
  return (
    <div ref={box} className="relative w-full max-w-[460px]">
      <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" aria-hidden="true" />
      <input
        ref={input}
        type="search"
        role="combobox"
        aria-expanded={showList}
        aria-controls={listId}
        aria-label="Buscar no Caderno, roadmaps, projetos, cursos, tarefas e metas"
        placeholder="Buscar ( / )"
        value={term}
        onFocus={() => setOpen(true)}
        onChange={(event) => {
          setTerm(event.target.value);
          setActive(0);
          setOpen(true);
        }}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") setActive((index) => Math.min(index + 1, results.length - 1));
          else if (event.key === "ArrowUp") setActive((index) => Math.max(index - 1, 0));
          else if (event.key === "Enter" && results[active]) go(results[active]);
          else if (event.key === "Escape") setOpen(false);
          else return;
          event.preventDefault();
        }}
        className="h-10 w-full rounded-[10px] border border-line-strong bg-raised pl-9 pr-3 text-[14px] text-ink placeholder:text-faint hover:border-ink focus-visible:border-accent [box-shadow:inset_0_2px_0_rgb(0_0_0/0.08)]"
      />
      {showList && (
        <ul id={listId} role="listbox" className="absolute left-0 right-0 top-12 z-30 overflow-hidden rounded-2xl border border-line-strong bg-surface p-1 shadow-[0_3px_0_var(--line)]">
          {results.length === 0 ? (
            <li className="px-3 py-2.5 text-[13px] text-muted">Nada encontrado para “{term.trim()}”.</li>
          ) : (
            results.map((result, index) => (
              <li
                key={result.key}
                role="option"
                aria-selected={index === active}
                onMouseEnter={() => setActive(index)}
                onMouseDown={(event) => {
                  event.preventDefault();
                  go(result);
                }}
                className={`flex cursor-pointer items-center justify-between gap-3 rounded-xl px-3 py-2 text-[13px] ${index === active ? "bg-accent text-on-accent" : ""}`}
              >
                <span className="min-w-0">
                  <span className="block truncate">{result.title}</span>
                  {result.detail && <span className="block truncate text-xs opacity-70">{result.detail}</span>}
                </span>
                <span className="tag shrink-0 rounded-[5px] border border-current px-1.5 opacity-80">{result.kind}</span>
              </li>
            ))
          )}
        </ul>
      )}
    </div>
  );
}
