import { useQuery } from "@tanstack/react-query";
import { Check, ChevronLeft, ChevronRight, Plus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { Button, Empty, ErrorNote, Loaded, Modal, PageHeader, SelectField, TextField, useAction } from "../components/ui";
import { api, queryString } from "../lib/api";
import { formatMinutes, today } from "../lib/format";
import { mondayOf, shiftWeek, weekdayLabel, weekRangeLabel } from "../lib/schedule";
import type { Course, ScheduleDay, ScheduleItem, ScheduleWeek, Video } from "../lib/types";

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

function ItemRow({ item, weekDays }: { item: ScheduleItem; weekDays: string[] }) {
  const toggle = useAction((done: boolean) => api.patch(`/schedule/${item.id}`, { done }));
  const move = useAction((date: string) => api.patch(`/schedule/${item.id}`, { date }));
  const remove = useAction(() => api.delete(`/schedule/${item.id}`));
  const title = item.kind === "video" && item.course_id && item.video_id ? (
    <Link to={`/aulas/curso/${item.course_id}/video/${item.video_id}`} className={`hover:text-accent-ink ${item.done ? "text-faint line-through" : ""}`}>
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
          <span>{item.kind === "video" ? "Vídeo" : "Atividade"}</span>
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
    <section aria-label={weekdayLabel(day.date)} className={`flex min-w-0 flex-col rounded-2xl border bg-surface p-3.5 ${isToday ? "border-accent/60 shadow-[0_0_0_1px_var(--accent),0_10px_30px_var(--glow)]" : "border-line"}`}>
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
          <div className="flex items-center gap-2">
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
