import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, Check, CirclePlay, Download, Plus, Search } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { CourseWeeks } from "../components/CourseWeeks";
import { Badge, Button, Card, DeleteButton, Empty, ErrorNote, Loaded, Modal, PageHeader, Progress, TextArea, TextField, useAction } from "../components/ui";
import { api } from "../lib/api";
import { formValues, formatMinutes } from "../lib/format";
import {
  embedUrl,
  filterCourses,
  neighbors,
  sortVideos,
  technologyTabs,
  videoStatusLabel,
  type CourseStatusFilter,
} from "../lib/library";
import type { Course, CourseDetail, Video } from "../lib/types";

const STATUS_FILTERS: [CourseStatusFilter, string][] = [
  ["all", "Todos"],
  ["not_started", "Não iniciados"],
  ["in_progress", "Em andamento"],
  ["completed", "Concluídos"],
];

function Thumb({ url, title, className = "" }: { url: string | null; title: string; className?: string }) {
  return url ? (
    <img src={url} alt="" loading="lazy" className={`aspect-video w-full rounded-lg bg-raised object-cover ${className}`} />
  ) : (
    <div className={`grid aspect-video w-full place-items-center rounded-lg bg-raised text-faint ${className}`} role="img" aria-label={`Sem capa: ${title}`}>
      <CirclePlay size={28} />
    </div>
  );
}

function CourseForm({ onDone }: { onDone: (course: Course) => void }) {
  const save = useAction((values: Record<string, unknown>) => api.post<Course>("/courses", values));
  return (
    <form
      className="space-y-3"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        save.mutate(formValues(new FormData(event.currentTarget)), { onSuccess: (course) => onDone(course as Course) });
      }}
    >
      <TextField label="Nome do curso" name="title" placeholder="Python do zero" required />
      <TextField label="Tecnologia" name="technology" placeholder="Python" />
      <TextArea label="Descrição" name="description" />
      <ErrorNote error={save.error} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        Criar curso
      </Button>
    </form>
  );
}

function PlaylistForm({ onDone }: { onDone: (course: CourseDetail) => void }) {
  const save = useAction((values: Record<string, unknown>) => api.post<CourseDetail>("/courses/import-playlist", values));
  return (
    <form
      className="space-y-3"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        save.mutate(formValues(new FormData(event.currentTarget)), { onSuccess: (course) => onDone(course as CourseDetail) });
      }}
    >
      <TextField label="Link da playlist do YouTube" name="url" type="url" placeholder="https://www.youtube.com/playlist?list=..." required />
      <TextField label="Tecnologia" name="technology" placeholder="Python" />
      <TextField label="Nome do curso" name="title" hint="Opcional: sem nome, vale o título da playlist." />
      <p className="text-[12px] text-faint">Importa até 200 vídeos com título e duração. Exige a chave YOUTUBE_API_KEY configurada no servidor.</p>
      <ErrorNote error={save.error} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        <Download size={15} /> {save.isPending ? "Importando..." : "Importar playlist"}
      </Button>
    </form>
  );
}

function CourseCard({ course }: { course: Course }) {
  return (
    <li>
      <Link
        to={`/aulas/curso/${course.id}`}
        className="group block h-full rounded-2xl border border-line bg-surface p-3 transition-colors hover:border-line-strong hover:bg-raised/40"
      >
        <Thumb url={course.thumbnail_url} title={course.title} />
        <div className="px-1 pb-1 pt-3">
          {course.technology && <Badge tone="accent">{course.technology}</Badge>}
          <h3 className="mt-1.5 line-clamp-2 text-[15px] font-[600] group-hover:text-accent-ink">{course.title}</h3>
          <p className="mt-1 text-[12.5px] text-muted">
            {course.completed_videos} de {course.total_videos} concluídos
            {course.total_minutes > 0 && ` · ${formatMinutes(course.total_minutes)}`}
          </p>
          <div className="mt-2.5">
            <Progress value={course.progress_percent} label={`Progresso de ${course.title}`} />
          </div>
        </div>
      </Link>
    </li>
  );
}

export function LibraryPage() {
  const navigate = useNavigate();
  const courses = useQuery({ queryKey: ["courses"], queryFn: () => api.get<Course[]>("/courses") });
  // "/aulas?tecnologia=Python" (vindo do início) já abre essa aba.
  const [params] = useSearchParams();
  const [technology, setTechnology] = useState<string | null>(params.get("tecnologia"));
  const [status, setStatus] = useState<CourseStatusFilter>("all");
  const [search, setSearch] = useState("");
  const [dialog, setDialog] = useState<"course" | "playlist" | null>(null);
  return (
    <>
      <PageHeader
        title="Aulas"
        description="Seus cursos e vídeos de referência, organizados por tecnologia, para assistir sem sair da plataforma."
        action={
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => setDialog("playlist")}>
              <Download size={15} /> Importar playlist
            </Button>
            <Button variant="primary" onClick={() => setDialog("course")}>
              <Plus size={15} /> Novo curso
            </Button>
          </div>
        }
      />
      <Loaded query={courses}>
        {(all) => {
          if (all.length === 0) {
            return (
              <Empty
                action={
                  <Button variant="primary" onClick={() => setDialog("playlist")}>
                    Importar uma playlist
                  </Button>
                }
              >
                Você ainda não tem cursos. Importe uma playlist do YouTube, crie um curso à mão ou transforme um roadmap em curso.
              </Empty>
            );
          }
          const shown = filterCourses(all, { technology, status, search });
          const tabs = technologyTabs(all);
          return (
            <div className="space-y-5">
              {tabs.length > 0 && (
                <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Tecnologias">
                  {[null, ...tabs].map((tab) => (
                    <button
                      key={tab ?? "todas"}
                      type="button"
                      role="tab"
                      aria-selected={technology === tab}
                      onClick={() => setTechnology(tab)}
                      className={`h-8 rounded-full border px-3.5 text-[13px] transition-colors ${
                        technology === tab ? "border-accent bg-accent font-[560] text-on-accent" : "border-line bg-surface text-muted hover:border-line-strong hover:text-ink"
                      }`}
                    >
                      {tab ?? "Todas"}
                    </button>
                  ))}
                </div>
              )}
              <div className="flex flex-wrap items-center gap-3">
                <label className="relative min-w-56 flex-1 sm:max-w-sm">
                  <span className="sr-only">Buscar curso</span>
                  <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
                  <input className="control pl-9" placeholder="O que você quer estudar?" value={search} onChange={(event) => setSearch(event.target.value)} />
                </label>
                <select className="control w-auto" aria-label="Filtrar por situação" value={status} onChange={(event) => setStatus(event.target.value as CourseStatusFilter)}>
                  {STATUS_FILTERS.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>
              {shown.length === 0 ? (
                <Empty>Nenhum curso encontrado com esses filtros.</Empty>
              ) : (
                <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
                  {shown.map((course) => (
                    <CourseCard key={course.id} course={course} />
                  ))}
                </ul>
              )}
            </div>
          );
        }}
      </Loaded>
      {dialog === "course" && (
        <Modal title="Novo curso" onClose={() => setDialog(null)}>
          <CourseForm onDone={(course) => navigate(`/aulas/curso/${course.id}`)} />
        </Modal>
      )}
      {dialog === "playlist" && (
        <Modal title="Importar playlist do YouTube" onClose={() => setDialog(null)}>
          <PlaylistForm onDone={(course) => navigate(`/aulas/curso/${course.id}`)} />
        </Modal>
      )}
    </>
  );
}

function AddVideoForm({ courseId }: { courseId: number }) {
  const save = useAction((values: Record<string, unknown>) => api.post(`/courses/${courseId}/videos`, values));
  return (
    <form
      className="grid gap-3 sm:grid-cols-[1fr_1fr_8rem_auto] sm:items-end"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const form = event.currentTarget;
        save.mutate(formValues(new FormData(form), { numbers: ["duration_minutes"] }), { onSuccess: () => form.reset() });
      }}
    >
      <TextField label="Link do vídeo" name="url" type="url" placeholder="https://www.youtube.com/watch?v=..." required />
      <TextField label="Título" name="title" hint="Opcional: o título do YouTube é buscado." />
      <TextField label="Minutos" name="duration_minutes" type="number" min={0} max={1440} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        <Plus size={15} /> Adicionar
      </Button>
      <div className="sm:col-span-4">
        <ErrorNote error={save.error} />
      </div>
    </form>
  );
}

function VideoRow({ video, active, courseId }: { video: Video; active?: boolean; courseId: number }) {
  return (
    <li>
      <Link
        to={`/aulas/curso/${courseId}/video/${video.id}`}
        aria-current={active ? "true" : undefined}
        className={`flex items-center gap-3 rounded-lg px-2.5 py-2 text-[13.5px] transition-colors ${active ? "bg-accent/12 text-ink" : "hover:bg-raised"}`}
        data-course={courseId}
      >
        <span
          className={`grid size-6 shrink-0 place-items-center rounded-full border ${video.completed_at ? "border-ok bg-ok/15 text-ok" : "border-line-strong text-transparent"}`}
          aria-hidden="true"
        >
          <Check size={13} />
        </span>
        <span className="min-w-0 flex-1">
          <span className={`block truncate ${video.completed_at ? "text-muted" : ""}`}>{video.title}</span>
          <span className="block text-[11.5px] text-faint">
            {videoStatusLabel(video)}
            {video.duration_minutes > 0 && ` · ${formatMinutes(video.duration_minutes)}`}
          </span>
        </span>
      </Link>
    </li>
  );
}

export function CoursePage() {
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const query = useQuery({ queryKey: ["courses", id], queryFn: () => api.get<CourseDetail>(`/courses/${id}`), enabled: Number.isInteger(id) });
  const remove = useAction(() => api.delete(`/courses/${id}`), () => navigate("/aulas"));
  return (
    <Loaded query={query}>
      {(course) => {
        const videos = sortVideos(course.videos);
        const first = videos.find((video) => !video.completed_at) ?? videos[0];
        return (
          <>
            <Link to="/aulas" className="mb-4 inline-flex items-center gap-1.5 text-[13px] text-muted hover:text-ink">
              <ArrowLeft size={14} /> Aulas
            </Link>
            <PageHeader
              title={course.title}
              description={course.description ?? undefined}
              action={
                first && (
                  <Link to={`/aulas/curso/${course.id}/video/${first.id}`} className="inline-flex h-9 items-center gap-1.5 rounded-md bg-accent px-4 text-[13px] font-[560] text-on-accent hover:brightness-105">
                    <CirclePlay size={15} /> {course.completed_videos > 0 ? "Continuar" : "Começar"}
                  </Link>
                )
              }
            />
            <div className="mb-6 max-w-xl space-y-2">
              <div className="flex flex-wrap items-center gap-2 text-[13px] text-muted">
                {course.technology && <Badge tone="accent">{course.technology}</Badge>}
                <span>
                  {course.completed_videos} de {course.total_videos} concluídos · {course.progress_percent}%
                </span>
                {course.total_minutes > 0 && <span>· {formatMinutes(course.completed_minutes)} de {formatMinutes(course.total_minutes)}</span>}
              </div>
              <Progress value={course.progress_percent} label={`Progresso de ${course.title}`} />
            </div>
            <div className="space-y-5">
              <CourseWeeks courseId={course.id} />
              <Card title="Vídeos">
                {videos.length === 0 ? (
                  <Empty>Nenhum vídeo ainda. Cole o link de um vídeo do YouTube abaixo.</Empty>
                ) : (
                  <ul className="space-y-0.5">
                    {videos.map((video) => (
                      <VideoRow key={video.id} video={video} courseId={course.id} />
                    ))}
                  </ul>
                )}
              </Card>
              <Card title="Adicionar vídeo">
                <AddVideoForm courseId={course.id} />
              </Card>
              <ErrorNote error={remove.error} />
              <DeleteButton label="Excluir curso" onConfirm={() => remove.mutate()} />
            </div>
          </>
        );
      }}
    </Loaded>
  );
}

export function VideoPage() {
  const params = useParams();
  const id = Number(params.videoId);
  const courseId = Number(params.courseId);
  const client = useQueryClient();
  const course = useQuery({ queryKey: ["courses", courseId], queryFn: () => api.get<CourseDetail>(`/courses/${courseId}`), enabled: Number.isInteger(courseId) });
  const data = course.data;
  const current = data?.videos.find((item) => item.id === id);

  // Abrir o vídeo registra "onde parou", para o botão "Continue de onde parou".
  const startedFor = current?.id;
  const lastSeconds = current?.last_position_seconds ?? 0;
  useEffect(() => {
    if (startedFor === undefined) return;
    api
      .patch(`/videos/${startedFor}`, { last_position_seconds: Math.max(lastSeconds, 1) })
      .then(() => client.invalidateQueries({ queryKey: ["library"] }))
      .catch(() => undefined);
    // Só quando o vídeo abre, não a cada atualização da lista.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [startedFor]);

  const toggle = useAction((completed: boolean) => api.patch(`/videos/${id}`, { completed }));
  if (course.isError) return <ErrorNote error={course.error} />;
  if (!data) return <p className="py-6 text-muted">Carregando...</p>;
  if (!current) return <ErrorNote error={new Error("Vídeo não encontrado neste curso.")} />;

  const { previous, next } = neighbors(data.videos, current.id);
  const src = embedUrl(current.youtube_id);
  const done = Boolean(current.completed_at);
  return (
    <>
      <nav aria-label="Trilha de navegação" className="mb-4 flex flex-wrap items-center gap-1.5 text-[13px] text-muted">
        <Link to="/aulas" className="hover:text-ink">
          Aulas
        </Link>
        <span aria-hidden="true">/</span>
        <Link to={`/aulas/curso/${data.id}`} className="hover:text-ink">
          {data.title}
        </Link>
      </nav>
      <div className="grid gap-5 xl:grid-cols-[1fr_340px]">
        <div className="min-w-0 space-y-4">
          <div className="aspect-video overflow-hidden rounded-xl border border-line bg-black">
            {src ? (
              <iframe
                key={current.id}
                src={src}
                title={current.title}
                className="size-full"
                allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen"
                referrerPolicy="strict-origin-when-cross-origin"
                allowFullScreen
              />
            ) : (
              <p className="grid size-full place-items-center text-muted">Este vídeo tem um identificador inválido.</p>
            )}
          </div>
          <h1 className="font-serif text-[24px] leading-tight">{current.title}</h1>
          <div className="flex flex-wrap items-center gap-2">
            <Button variant={done ? "ghost" : "primary"} className="h-9" disabled={toggle.isPending} onClick={() => toggle.mutate(!done)} aria-pressed={done}>
              <Check size={15} /> {done ? "Assistido (desfazer)" : "Marcar como assistido"}
            </Button>
            <div className="ml-auto flex gap-2">
              {previous ? (
                <Link to={`/aulas/curso/${data.id}/video/${previous.id}`} className="inline-flex h-9 items-center gap-1.5 rounded-md border border-line bg-surface px-3 text-[13px] hover:border-line-strong hover:bg-raised">
                  <ArrowLeft size={14} /> Anterior
                </Link>
              ) : (
                <Button className="h-9" disabled>
                  <ArrowLeft size={14} /> Anterior
                </Button>
              )}
              {next ? (
                <Link to={`/aulas/curso/${data.id}/video/${next.id}`} className="inline-flex h-9 items-center gap-1.5 rounded-md border border-line bg-surface px-3 text-[13px] hover:border-line-strong hover:bg-raised">
                  Próxima <ArrowRight size={14} />
                </Link>
              ) : (
                <Button className="h-9" disabled>
                  Próxima <ArrowRight size={14} />
                </Button>
              )}
            </div>
          </div>
          <ErrorNote error={toggle.error} />
        </div>
        <Card title="Playlist" className="self-start">
          <p className="mb-3 text-[12.5px] text-muted">
            {data.completed_videos} de {data.total_videos} concluídos
          </p>
          <ul className="max-h-[60vh] space-y-0.5 overflow-y-auto">
            {sortVideos(data.videos).map((item) => (
              <VideoRow key={item.id} video={item} active={item.id === current.id} courseId={data.id} />
            ))}
          </ul>
        </Card>
      </div>
    </>
  );
}
