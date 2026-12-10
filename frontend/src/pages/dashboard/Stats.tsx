import type { ReactNode } from "react";
import { Link } from "react-router";
import { Progress } from "../../components/ui";

/** Uma placa de indicador: legenda serigrafada em cima e o número num display azul claro. */
function Stat({ label, value, children, to }: { label: string; value: ReactNode; children?: ReactNode; to?: string }) {
  return (
    <div className="card relative flex min-w-0 flex-col gap-3 p-4 last:col-span-2 xl:last:col-span-1">
      <p className="tag text-muted">
        {to ? (
          <Link to={to} className="underline decoration-line-strong underline-offset-4 hover:text-accent-ink">
            {label}
          </Link>
        ) : (
          label
        )}
      </p>
      <p className="display num px-3 py-2 text-[30px] leading-none">{value}</p>
      {children && <div className="text-[13px] text-muted">{children}</div>}
    </div>
  );
}

export interface StatsData {
  progress: { completed: number; total: number; percent: number };
  goalsInProgress: number;
  featuredGoal: { title: string; percent: number } | null;
  tasksPending: number;
  tasksDueToday: number;
  tasksOverdue: number;
  projectsActive: number;
  projectsCompleted: number;
  streak: number;
  longestStreak: number | null;
}

export function Stats({ data }: { data: StatsData }) {
  const taskNote = [
    data.tasksOverdue ? `${data.tasksOverdue} atrasada${data.tasksOverdue > 1 ? "s" : ""}` : null,
    data.tasksDueToday ? `${data.tasksDueToday} para hoje` : null,
  ]
    .filter(Boolean)
    .join(" · ");
  return (
    <section aria-label="Indicadores gerais" className="grid grid-cols-2 gap-4 xl:grid-cols-5">
      <Stat label="Progresso geral" value={`${data.progress.percent}%`}>
        <Progress value={data.progress.percent} label="Progresso geral dos estudos" />
        <span className="mt-2 block">{data.progress.total ? `${data.progress.completed} de ${data.progress.total} conteúdos` : "Sem roadmap ainda"}</span>
      </Stat>
      <Stat label="Metas em andamento" value={data.goalsInProgress} to="/metas">
        {data.featuredGoal ? (
          <span className="block truncate" title={data.featuredGoal.title}>
            {data.featuredGoal.title}: {data.featuredGoal.percent}%
          </span>
        ) : (
          "Nenhuma em andamento"
        )}
      </Stat>
      <Stat label="Tarefas pendentes" value={data.tasksPending} to="/tarefas">
        {taskNote || "Nada vencendo hoje"}
      </Stat>
      <Stat label="Projetos ativos" value={data.projectsActive} to="/projetos">
        {data.projectsCompleted === 1 ? "1 concluído" : `${data.projectsCompleted} concluídos`}
      </Stat>
      <Stat label="Sequência de estudos" value={data.streak === 1 ? "1 dia" : `${data.streak} dias`}>
        {data.longestStreak !== null ? `Recorde: ${data.longestStreak} ${data.longestStreak === 1 ? "dia" : "dias"}` : "Estude hoje para manter"}
      </Stat>
    </section>
  );
}
