import { useQuery } from "@tanstack/react-query";
import { ArrowRight, GraduationCap, PlayCircle } from "lucide-react";
import { Link } from "react-router";
import { Card, Empty } from "../../components/ui";
import { api } from "../../lib/api";
import { formatMinutes } from "../../lib/format";
import type { ContinueRead, LibraryGroup } from "../../lib/types";

/** "Continue de onde parou": o último vídeo aberto, ou o próximo pendente do mesmo curso. */
export function ContinueWatchingCard() {
  const query = useQuery({ queryKey: ["library", "continue"], queryFn: () => api.get<ContinueRead | null>("/library/continue") });
  const data = query.data;
  return (
    <Card
      title="Continue de onde parou"
      icon={<PlayCircle size={15} />}
      className="xl:col-span-5"
      action={
        <Link to="/aulas" className="inline-flex items-center gap-1 text-[12.5px] text-accent-ink hover:underline">
          Ver aulas <ArrowRight size={13} />
        </Link>
      }
    >
      {query.isPending ? (
        <div className="h-32 animate-pulse rounded-xl bg-raised/60" />
      ) : !data ? (
        <Empty action={<Link to="/aulas" className="text-accent-ink underline">Abrir a Biblioteca</Link>}>
          Nenhum vídeo em andamento. Abra uma aula para ela aparecer aqui.
        </Empty>
      ) : (
        <Link
          to={`/aulas/curso/${data.course.id}/video/${data.video.id}`}
          className="group flex gap-4 rounded-xl border border-line bg-raised/40 p-3 transition-colors hover:border-line-strong"
        >
          <span className="relative block aspect-video w-40 shrink-0 overflow-hidden rounded-lg bg-canvas">
            <img src={data.video.thumbnail_url} alt="" loading="lazy" className="size-full object-cover" />
            <span className="absolute inset-0 grid place-items-center bg-black/30 text-white opacity-90 transition-opacity group-hover:opacity-100" aria-hidden="true">
              <PlayCircle size={34} />
            </span>
          </span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-[11.5px] uppercase tracking-[0.08em] text-faint">{data.course.technology ?? "Aula"}</span>
            <span className="mt-0.5 block text-[15px] font-[600] leading-snug [overflow-wrap:anywhere] group-hover:text-accent-ink">{data.video.title}</span>
            <span className="mt-1 block truncate text-[12.5px] text-muted">{data.course.title}</span>
            <span className="mt-3 flex items-center gap-2.5">
              <span
                className="h-1.5 flex-1 overflow-hidden rounded-full bg-line"
                role="progressbar"
                aria-label={`Progresso de ${data.course.title}`}
                aria-valuenow={data.course.progress_percent}
                aria-valuemin={0}
                aria-valuemax={100}
              >
                <span className="block h-full rounded-full bg-accent" style={{ width: `${data.course.progress_percent}%` }} />
              </span>
              <span className="text-[12px] text-muted">{data.course.progress_percent}%</span>
            </span>
          </span>
        </Link>
      )}
    </Card>
  );
}

/** Progresso da Biblioteca por tecnologia, calculado dos vídeos realmente assistidos. */
export function TechnologyProgressCard() {
  const query = useQuery({ queryKey: ["library"], queryFn: () => api.get<LibraryGroup[]>("/library") });
  const groups = query.data ?? [];
  return (
    <Card
      title="Aulas por tecnologia"
      icon={<GraduationCap size={15} />}
      className="xl:col-span-7"
      action={
        <Link to="/aulas" className="inline-flex items-center gap-1 text-[12.5px] text-accent-ink hover:underline">
          Biblioteca <ArrowRight size={13} />
        </Link>
      }
    >
      {query.isPending ? (
        <div className="h-32 animate-pulse rounded-xl bg-raised/60" />
      ) : groups.length === 0 ? (
        <Empty action={<Link to="/aulas" className="text-accent-ink underline">Adicionar cursos e playlists</Link>}>
          Cadastre cursos e playlists do YouTube para acompanhar seu progresso por tecnologia.
        </Empty>
      ) : (
        <ul className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
          {groups.slice(0, 6).map((group) => (
            <li key={group.technology}>
              <Link to={`/aulas?tecnologia=${encodeURIComponent(group.technology)}`} className="block rounded-lg p-1.5 -m-1.5 transition-colors hover:bg-raised/60">
                <span className="flex items-baseline justify-between gap-3 text-[13.5px]">
                  <span className="truncate font-[560]">{group.technology}</span>
                  <span className="shrink-0 text-[12px] text-muted">{group.progress_percent}%</span>
                </span>
                <span
                  className="mt-1.5 block h-1.5 overflow-hidden rounded-full bg-raised"
                  role="progressbar"
                  aria-label={`Progresso em ${group.technology}`}
                  aria-valuenow={group.progress_percent}
                  aria-valuemin={0}
                  aria-valuemax={100}
                >
                  <span className="block h-full rounded-full bg-chart" style={{ width: `${group.progress_percent}%` }} />
                </span>
                <span className="mt-1 block text-[11.5px] text-faint">
                  {group.completed_videos} de {group.total_videos} vídeos · {formatMinutes(group.completed_minutes)} de {formatMinutes(group.total_minutes)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
