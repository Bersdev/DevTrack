import { useQuery } from "@tanstack/react-query";
import { Check, ChevronLeft, ChevronRight, Plus, Sparkles, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { Checklist } from "../components/Checklist";
import { Button, Empty, ErrorNote, Loaded, Modal, PageHeader, SelectField, TextField, useAction } from "../components/ui";
import { api, queryString } from "../lib/api";
import { formatMinutes, formatShortDate, today } from "../lib/format";
import { addDays, mondayOf, shiftWeek, weekdayLabel, weekRangeLabel } from "../lib/schedule";
import type { Course, RoadmapMapSummary, ScheduleDay, ScheduleItem, ScheduleWeek, Video } from "../lib/types";

function AddForm({ date, onDone }: { date: string; onDone: () => void }) {
  const [mode, setMode] = useState<"video" | "free">("video");
  const courses = useQuery({ queryKey: ["courses"], queryFn: () => api.get<Course[]>("/courses") });
  const [courseId, setCourseId] = useState("");
  const course = useQuery({
    queryKey: ["courses", Number(courseId)],
    queryFn: () => api.get<{ videos: Video[] }>(`/courses/${courseId}`),
    enabled: Boolean(courseId),
  });
  const add = useAction((values: Record<string, unknown>) => api.post("/schedule", values), onDone);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (mode === "video") {
      add.mutate({ date, video_id: Number(form.get("video_id")) });
    } else {
      add.mutate({ date, title: String(form.get("title")).trim(), planned_minutes: Number(form.get("planned_minutes")) });
    }
  }

  const withVideos = (courses.data ?? []).filter((item) => item.total_videos > 0);
  return (
    <form onSubmit={submit} className="space-y-4">
      <div role="group" aria-label="Tipo de item" className="flex rounded-lg border border-line bg-canvas/40 p-0.5">
        {(["video", "free"] as const).map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={mode === value}
            onClick={() => setMode(value)}
            className={`flex-1 rounded-md px-3 py-1.5 text-[13px] ${mode === value ? "bg-accent font-[600] text-on-accent" : "text-muted hover:text-ink"}`}
          >
            {value === "video" ? "Vídeo da Biblioteca" : "Outra atividade"}
          </button>
        ))}
      </div>
      {mode === "video" ? (
        withVideos.length === 0 ? (
          <Empty action={<Link to="/aulas" className="text-accent-ink underline">Abrir a Biblioteca</Link>}>Cadastre um curso com vídeos para agendá-los.</Empty>
        ) : (
          <>
            <SelectField label="Curso" value={courseId} onChange={(event) => setCourseId(event.target.value)} allowEmpty="Escolha um curso" choices={withVideos.map((item) => [String(item.id), item.title])} required />
            {courseId && (
              <SelectField
                key={courseId}
                label="Vídeo"
                name="video_id"
                allowEmpty="Escolha um vídeo"
                choices={(course.data?.videos ?? []).filter((video) => !video.completed_at).map((video) => [String(video.id), `${video.title} (${formatMinutes(video.duration_minutes)})`])}
                required
              />
            )}
          </>
        )
      ) : (
        <>
          <TextField label="O que estudar ou fazer" name="title" maxLength={200} required placeholder="Ex.: resolver exercícios de listas" />
          <TextField label="Tempo previsto (minutos)" name="planned_minutes" type="number" min={1} max={1440} defaultValue={30} required />
        </>
      )}
      <ErrorNote error={add.error} />
      <div className="flex justify-end">
        <Button variant="primary" type="submit" disabled={add.isPending || (mode === "video" && withVideos.length === 0)}>
          {add.isPending ? "Salvando..." : "Adicionar ao cronograma"}
        </Button>
      </div>
    </form>
  );
}

const WEEKDAY_NAMES = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"];
const DEFAULT_MINUTES = [90, 90, 90, 90, 90, 60, 0];

interface Generated {
  created: number;
  week_start: string;
  planned_minutes: number;
  left_over_minutes: number;
  first_date: string | null;
  last_date: string | null;
}

/** Sexta, sábado e domingo: o mais útil é começar o plano na próxima segunda, com a semana inteira. */
function defaultStart(): "today" | "monday" {
  return [5, 6, 0].includes(new Date().getDay()) ? "monday" : "today";
}

function GenerateForm({ onDone }: { onDone: (result: Generated) => void }) {
  const courses = useQuery({ queryKey: ["courses"], queryFn: () => api.get<Course[]>("/courses") });
  const maps = useQuery({ queryKey: ["maps"], queryFn: () => api.get<RoadmapMapSummary[]>("/maps") });
  const [minutes, setMinutes] = useState<number[]>(DEFAULT_MINUTES);
  const [topicMinutes, setTopicMinutes] = useState(30);
  const [weeks, setWeeks] = useState<string>("finish");
  const [startChoice, setStartChoice] = useState<"today" | "monday">(defaultStart);
  const [off, setOff] = useState<{ course: Set<number>; map: Set<number> }>({ course: new Set(), map: new Set() });
  const generate = useAction((values: Record<string, unknown>) => api.post<Generated>("/schedule/generate", values));

  const usableCourses = (courses.data ?? []).filter((course) => course.total_videos > course.completed_videos);
  const usableMaps = (maps.data ?? []).filter((map) => map.progress.total > map.progress.done);
  const total = minutes.reduce((sum, value) => sum + value, 0);
  // Estimativa do que será distribuído: duração dos vídeos pendentes + minutos por tópico dos mapas.
  const pendingMinutes =
    usableCourses.filter((course) => !off.course.has(course.id)).reduce((sum, course) => sum + (course.total_minutes - course.completed_minutes), 0) +
    usableMaps.filter((map) => !off.map.has(map.id)).reduce((sum, map) => sum + (map.progress.total - map.progress.done) * topicMinutes, 0);
  const weeksNeeded = total > 0 ? Math.max(1, Math.min(104, Math.ceil(pendingMinutes / total) + 1)) : 1;

  function toggle(kind: "course" | "map", id: number) {
    setOff((current) => {
      const next = new Set(current[kind]);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return { ...current, [kind]: next };
    });
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    generate.mutate(
      {
        start: startChoice === "monday" ? addDays(mondayOf(today()), 7) : today(),
        weeks: weeks === "finish" ? weeksNeeded : Number(weeks),
        minutes_per_day: minutes,
        topic_minutes: topicMinutes,
        replace: form.get("replace") === "on",
        course_ids: usableCourses.filter((course) => !off.course.has(course.id)).map((course) => course.id),
        map_ids: usableMaps.filter((map) => !off.map.has(map.id)).map((map) => map.id),
      },
      { onSuccess: (result) => onDone(result as Generated) },
    );
  }

  return (
    <form onSubmit={submit} className="space-y-5">
      <p className="text-[13px] text-muted">
        O app distribui os <strong>vídeos pendentes</strong> dos seus cursos e os <strong>tópicos pendentes</strong> dos seus mapas pelos dias, sem passar do tempo que você tem em cada um.
      </p>
      <fieldset>
        <legend className="mb-2 text-[13px] font-medium text-muted">O que entra no cronograma</legend>
        {usableCourses.length + usableMaps.length === 0 ? (
          <Empty action={<Link to="/aulas" className="text-accent-ink underline">Abrir a Biblioteca</Link>}>Nada pendente: cadastre cursos com vídeos ou importe um mapa.</Empty>
        ) : (
          <ul className="max-h-40 space-y-1.5 overflow-auto rounded-lg border border-line p-2">
            {usableCourses.map((course) => (
              <li key={`c${course.id}`}>
                <label className="flex items-center gap-2 text-[13px]">
                  <input type="checkbox" checked={!off.course.has(course.id)} onChange={() => toggle("course", course.id)} />
                  <span className="min-w-0 truncate">{course.title}</span>
                  <span className="ml-auto shrink-0 text-[11.5px] text-faint">{course.total_videos - course.completed_videos} vídeos</span>
                </label>
              </li>
            ))}
            {usableMaps.map((map) => (
              <li key={`m${map.id}`}>
                <label className="flex items-center gap-2 text-[13px]">
                  <input type="checkbox" checked={!off.map.has(map.id)} onChange={() => toggle("map", map.id)} />
                  <span className="min-w-0 truncate">{map.title}</span>
                  <span className="ml-auto shrink-0 text-[11.5px] text-faint">{map.progress.total - map.progress.done} tópicos</span>
                </label>
              </li>
            ))}
          </ul>
        )}
      </fieldset>
      <fieldset>
        <legend className="mb-2 text-[13px] font-medium text-muted">Minutos livres por dia ({formatMinutes(total)} por semana)</legend>
        <div className="grid grid-cols-7 gap-1.5">
          {WEEKDAY_NAMES.map((name, index) => (
            <label key={name} className="block text-center text-[11.5px] text-faint">
              {name}
              <input
                type="number"
                min={0}
                max={1440}
                step={15}
                aria-label={`Minutos livres na ${name}`}
                value={minutes[index]}
                onChange={(event) => setMinutes((current) => current.map((value, position) => (position === index ? Math.max(0, Math.min(1440, Number(event.target.value) || 0)) : value)))}
                className="control mt-1 px-1 text-center"
              />
            </label>
          ))}
        </div>
      </fieldset>
      <div className="grid gap-3 sm:grid-cols-3">
        <SelectField label="Começar em" value={startChoice} onChange={(event) => setStartChoice(event.target.value as "today" | "monday")} choices={[["today", "Hoje"], ["monday", "Próxima segunda-feira"]]} />
        <SelectField
          label="Semanas a planejar"
          value={weeks}
          onChange={(event) => setWeeks(event.target.value)}
          choices={[["finish", `Até terminar (~${weeksNeeded} sem.)`], ...[1, 2, 4, 8, 12, 26, 52].map((n): [string, string] => [String(n), n === 1 ? "1 semana" : `${n} semanas`])]}
        />
        <TextField label="Min. por tópico de mapa" type="number" min={1} max={480} value={topicMinutes} onChange={(event) => setTopicMinutes(Math.max(1, Math.min(480, Number(event.target.value) || 1)))} hint="Vídeos usam a duração deles." />
      </div>
      <p className="rounded-lg border border-line bg-raised/50 px-3 py-2 text-[12.5px] text-muted">
        {pendingMinutes === 0
          ? "Nada pendente nas fontes escolhidas."
          : total === 0
            ? "Informe o tempo livre em algum dia."
            : `Conteúdo pendente: cerca de ${formatMinutes(pendingMinutes)}. Com ${formatMinutes(total)} por semana, dá para terminar em cerca de ${Math.ceil(pendingMinutes / total)} semana${Math.ceil(pendingMinutes / total) === 1 ? "" : "s"}.`}
      </p>
      <label className="flex items-start gap-2 text-[13px] text-muted">
        <input type="checkbox" name="replace" defaultChecked className="mt-0.5" />
        <span>Substituir o plano automático anterior (o que você já concluiu e o que adicionou à mão ficam).</span>
      </label>
      <ErrorNote error={generate.error} />
      <div className="flex justify-end">
        <Button variant="primary" type="submit" disabled={generate.isPending || total === 0 || usableCourses.length + usableMaps.length === 0}>
          <Sparkles size={14} /> {generate.isPending ? "Montando..." : "Montar cronograma"}
        </Button>
      </div>
    </form>
  );
}

function ItemRow({ item, weekDays }: { item: ScheduleItem; weekDays: string[] }) {
  const toggle = useAction((done: boolean) => api.patch(`/schedule/${item.id}`, { done }));
  const move = useAction((date: string) => api.patch(`/schedule/${item.id}`, { date }));
  const remove = useAction(() => api.delete(`/schedule/${item.id}`));
  const target =
    item.kind === "video" && item.course_id && item.video_id
      ? `/aulas/curso/${item.course_id}/video/${item.video_id}`
      : item.kind === "map" && item.map_id
        ? `/roadmaps/mapa/${item.map_id}`
        : null;
  const title = target ? (
    <Link to={target} className={`hover:text-accent-ink ${item.done ? "text-faint line-through" : ""}`}>
      {item.title}
    </Link>
  ) : (
    <span className={item.done ? "text-faint line-through" : ""}>{item.title}</span>
  );
  return (
    <li className="group flex items-start gap-2.5 rounded-lg border border-line bg-canvas/40 p-2.5">
      <button
        type="button"
        role="checkbox"
        aria-checked={item.done}
        aria-label={item.done ? `Reabrir ${item.title}` : `Concluir ${item.title}`}
        disabled={toggle.isPending}
        onClick={() => toggle.mutate(!item.done)}
        className={`mt-0.5 grid size-5 shrink-0 place-items-center rounded-full border transition-colors ${item.done ? "border-accent bg-accent text-on-accent" : "border-line-strong text-transparent hover:border-accent hover:text-accent-ink"}`}
      >
        <Check size={12} strokeWidth={3} />
      </button>
      <div className="min-w-0 flex-1">
        <p className="text-[13px] leading-snug [overflow-wrap:anywhere]">{title}</p>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-[11.5px] text-faint">
          <span>{item.kind === "video" ? "Vídeo" : item.kind === "map" ? "Tópico do mapa" : "Atividade"}</span>
          <span>{formatMinutes(item.planned_minutes)}</span>
        </p>
        <div className="mt-1.5 flex items-center gap-1 opacity-100 sm:opacity-0 sm:transition-opacity sm:group-focus-within:opacity-100 sm:group-hover:opacity-100">
          <select
            aria-label={`Mover ${item.title} para outro dia`}
            value=""
            onChange={(event) => event.target.value && move.mutate(event.target.value)}
            className="h-6 rounded border border-line bg-surface px-1 text-[11px] text-muted"
          >
            <option value="">Mover…</option>
            {weekDays.filter((day) => day !== item.date).map((day) => (
              <option key={day} value={day}>
                {weekdayLabel(day)}
              </option>
            ))}
          </select>
          <button type="button" aria-label={`Remover ${item.title} do cronograma`} onClick={() => remove.mutate()} className="grid size-6 place-items-center rounded text-faint hover:bg-raised hover:text-danger">
            <Trash2 size={13} />
          </button>
        </div>
      </div>
    </li>
  );
}

function DayColumn({ day, isToday, weekDays, onAdd }: { day: ScheduleDay; isToday: boolean; weekDays: string[]; onAdd: () => void }) {
  return (
    <section aria-label={weekdayLabel(day.date)} className={`flex min-w-0 flex-col rounded-2xl border bg-surface p-3.5 ${isToday ? "border-accent ring-1 ring-accent" : "border-line"}`}>
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="text-[14px] font-[600]">
          {weekdayLabel(day.date)}
          {isToday && <span className="ml-2 rounded bg-accent/14 px-1.5 py-0.5 text-[10.5px] font-medium text-accent-ink">Hoje</span>}
        </h2>
        <span className="text-[12px] text-faint">{day.date.slice(8)}/{day.date.slice(5, 7)}</span>
      </div>
      <div className="mt-2 flex items-center gap-2">
        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-raised" role="progressbar" aria-label={`Progresso de ${weekdayLabel(day.date)}`} aria-valuenow={day.percent} aria-valuemin={0} aria-valuemax={100}>
          <div className="h-full rounded-full bg-accent transition-[width] duration-500" style={{ width: `${day.percent}%` }} />
        </div>
        <span className="w-9 text-right text-[11.5px] text-muted">{day.percent}%</span>
      </div>
      <p className="mt-1 text-[11.5px] text-faint">
        {day.planned_minutes ? `${formatMinutes(day.done_minutes)} de ${formatMinutes(day.planned_minutes)}` : "Nada planejado"}
      </p>
      <ul className="mt-3 flex-1 space-y-2">
        {day.items.map((item) => (
          <ItemRow key={item.id} item={item} weekDays={weekDays} />
        ))}
      </ul>
      <button type="button" onClick={onAdd} className="mt-3 flex h-8 items-center justify-center gap-1.5 rounded-lg border border-dashed border-line-strong text-[12.5px] text-muted transition-colors hover:border-accent hover:text-accent-ink">
        <Plus size={14} /> Adicionar
      </button>
    </section>
  );
}

export function SchedulePage() {
  const now = today();
  const [start, setStart] = useState(mondayOf(now));
  const [adding, setAdding] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const query = useQuery({
    queryKey: ["schedule", start],
    queryFn: () => api.get<ScheduleWeek>(`/schedule${queryString({ week_start: start })}`),
  });
  return (
    <>
      <PageHeader
        title="Cronograma"
        description="Planeje a semana: escolha vídeos da Biblioteca ou outras atividades para cada dia e acompanhe o que já fez."
        action={
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="primary" onClick={() => setGenerating(true)}>
              <Sparkles size={14} /> Montar automaticamente
            </Button>
            <Button aria-label="Semana anterior" onClick={() => setStart(shiftWeek(start, -1))}>
              <ChevronLeft size={16} />
            </Button>
            <Button onClick={() => setStart(mondayOf(now))} disabled={start === mondayOf(now)}>
              Esta semana
            </Button>
            <Button aria-label="Próxima semana" onClick={() => setStart(shiftWeek(start, 1))}>
              <ChevronRight size={16} />
            </Button>
          </div>
        }
      />
      {notice && (
        <p role="status" className="mb-4 rounded-lg border border-accent/40 bg-accent/10 px-4 py-2.5 text-[13px]">
          {notice}
        </p>
      )}
      <div className="mb-6 max-w-2xl">
        <Checklist key={start} scope={`week:${start}`} title={start === mondayOf(now) ? "Checklist desta semana" : "Checklist da semana"} />
      </div>
      {generating && (
        <Modal title="Montar cronograma automaticamente" onClose={() => setGenerating(false)}>
          <GenerateForm
            onDone={(result) => {
              setGenerating(false);
              setStart(mondayOf(result.first_date ?? now));
              setNotice(
                result.created === 0
                  ? "Nada novo para agendar: tudo o que estava pendente já está no cronograma."
                  : `${result.created} ${result.created === 1 ? "item distribuído" : "itens distribuídos"} (${formatMinutes(result.planned_minutes)}) de ${formatShortDate(result.first_date!).replace(/\.$/, "")} a ${formatShortDate(result.last_date!).replace(/\.$/, "")}.` +
                      (result.left_over_minutes > 0 ? ` Faltaram ${formatMinutes(result.left_over_minutes)} que não couberam nas semanas escolhidas: escolha mais semanas ou "Até terminar".` : " Todo o conteúdo pendente coube no plano."),
              );
            }}
          />
        </Modal>
      )}
      <Loaded query={query}>
        {(week) => {
          const days = week.days.map((day) => day.date);
          return (
            <>
              <div className="mb-5 flex flex-wrap items-center gap-x-6 gap-y-2 rounded-2xl border border-line bg-surface p-4">
                <div>
                  <p className="text-[12px] text-faint">Semana</p>
                  <p className="text-[16px] font-[600]">{weekRangeLabel(week.week_start, week.week_end)}</p>
                </div>
                <div className="min-w-[200px] flex-1">
                  <div className="flex justify-between text-[12.5px] text-muted">
                    <span>{week.planned_minutes ? `${formatMinutes(week.done_minutes)} de ${formatMinutes(week.planned_minutes)}` : "Nada planejado nesta semana"}</span>
                    <span>{week.percent}%</span>
                  </div>
                  <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-raised" role="progressbar" aria-label="Progresso da semana" aria-valuenow={week.percent} aria-valuemin={0} aria-valuemax={100}>
                    <div className="h-full rounded-full bg-accent transition-[width] duration-500" style={{ width: `${week.percent}%` }} />
                  </div>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4 2xl:grid-cols-7">
                {week.days.map((day) => (
                  <DayColumn key={day.date} day={day} isToday={day.date === now} weekDays={days} onAdd={() => setAdding(day.date)} />
                ))}
              </div>
              {adding && (
                <Modal title={`Adicionar em ${weekdayLabel(adding)}, ${adding.slice(8)}/${adding.slice(5, 7)}`} onClose={() => setAdding(null)}>
                  <AddForm date={adding} onDone={() => setAdding(null)} />
                </Modal>
              )}
            </>
          );
        }}
      </Loaded>
    </>
  );
}
