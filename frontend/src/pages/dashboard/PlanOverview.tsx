import { useQuery } from "@tanstack/react-query";
import { AlarmClock, CalendarCheck, CalendarDays, Milestone } from "lucide-react";
import { Link } from "react-router";
import { Card, DotLoader, ErrorNote, Progress } from "../../components/ui";
import { api } from "../../lib/api";
import { formatDate, formatMinutes } from "../../lib/format";
import { PIPELINE } from "../../lib/labels";
import { overdueCount } from "../../lib/plan";
import type { Overview } from "../../lib/types";
import { HoursTable } from "../Plan";

function TodayCard({ plan }: { plan: Overview["today_plan"] }) {
  return (
    <Card title="Hoje" icon={<CalendarCheck size={15} />} className="xl:col-span-3" action={<Link to="/cronograma" className="text-sm text-accent-ink underline">Cronograma</Link>}>
      {plan.items.length === 0 ? (
        <p className="text-sm text-faint">Nada no cronograma para hoje.</p>
      ) : (
        <ul className="space-y-1 text-sm">
          {plan.items.map((item) => (
            <li key={item.id} className={item.done ? "text-faint line-through" : ""}>
              {item.title} <span className="num text-faint">· {formatMinutes(item.planned_minutes)}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="mt-3 text-sm text-muted">
        Registrado hoje: <span className="num">{formatMinutes(plan.logged_minutes)}</span>
        {plan.planned_minutes > 0 && (
          <>
            {" "}
            · planejado <span className="num">{formatMinutes(plan.planned_minutes)}</span>
          </>
        )}
      </p>
    </Card>
  );
}

function WeekCard({ week }: { week: Overview["week"] }) {
  const { checklist } = week;
  return (
    <Card title="Semana" icon={<CalendarDays size={15} />} className="xl:col-span-3" action={<Link to="/plano" className="text-sm text-accent-ink underline">Metas de horas</Link>}>
      <HoursTable week={week.hours} />
      {checklist.total > 0 && (
        <p className="mt-3 text-sm text-muted">
          Checklist da semana: <span className="num">{checklist.done}</span> de <span className="num">{checklist.total}</span>
        </p>
      )}
    </Card>
  );
}

function OverdueCard({ overdue }: { overdue: Overview["overdue"] }) {
  const total = overdueCount(overdue);
  const rows: { key: string; text: string; date: string; to: string }[] = [
    ...overdue.tasks.map((t) => ({ key: `t${t.id}`, text: `Tarefa: ${t.title}`, date: t.due_date, to: "/tarefas" })),
    ...overdue.phases.map((p) => ({ key: `f${p.id}`, text: `Fase ${p.number}: ${p.name}`, date: p.end_date, to: "/plano" })),
    ...overdue.pipeline.map((i) => ({ key: `i${i.id}`, text: `${PIPELINE[i.pipeline]}: ${i.title}`, date: i.end_date, to: "/plano" })),
    ...overdue.posts.map((p) => ({ key: `p${p.id}`, text: `Post: ${p.title}`, date: p.planned_date, to: "/posts" })),
    ...overdue.course_weeks.map((w) => ({ key: `w${w.id}`, text: `${w.course_title}: ${w.label}`, date: w.study_date, to: `/aulas/curso/${w.course_id}` })),
  ].sort((a, b) => a.date.localeCompare(b.date));
  return (
    <Card title={`Atrasados (${total})`} icon={<AlarmClock size={15} />} className="xl:col-span-3">
      {total === 0 ? (
        <p className="text-sm text-faint">Nada atrasado.</p>
      ) : (
        <ul className="max-h-56 space-y-1 overflow-y-auto text-sm">
          {rows.map((row) => (
            <li key={row.key}>
              <Link to={row.to} className="hover:underline">
                {row.text}
              </Link>{" "}
              <span className="text-danger">· {formatDate(row.date)}</span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function ProgressCard({ overview }: { overview: Overview }) {
  const { progress, goals } = overview;
  const percent = (done: number, total: number) => (total ? (done / total) * 100 : 0);
  return (
    <Card title="Progresso do plano" icon={<Milestone size={15} />} className="xl:col-span-3" action={<Link to="/plano" className="text-sm text-accent-ink underline">Plano</Link>}>
      <div className="space-y-3 text-sm">
        <div>
          <div className="flex justify-between">
            <span>Fases concluídas</span>
            <span className="num text-muted">
              {progress.phases_done} de {progress.phases_total}
            </span>
          </div>
          <Progress value={percent(progress.phases_done, progress.phases_total)} label="Fases concluídas" />
        </div>
        <div>
          <div className="flex justify-between">
            <span>Semanas de curso</span>
            <span className="num text-muted">
              {progress.course_weeks_done} de {progress.course_weeks_total}
            </span>
          </div>
          <Progress value={percent(progress.course_weeks_done, progress.course_weeks_total)} label="Semanas de curso concluídas" />
        </div>
        {goals.length > 0 && (
          <p className="text-muted">
            Meta: <span className="text-ink">{goals[0].title}</span>
            {goals.length > 1 && ` e mais ${goals.length - 1}`}
          </p>
        )}
      </div>
    </Card>
  );
}

/** Resumo do plano no Início: hoje, a semana, o que atrasou e o progresso geral (R1). */
export function PlanOverview() {
  const query = useQuery({ queryKey: ["overview"], queryFn: () => api.get<Overview>("/planning/overview") });
  if (query.isPending) return <DotLoader />;
  if (query.isError) return <ErrorNote error={query.error} />;
  const overview = query.data;
  return (
    <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-12">
      <TodayCard plan={overview.today_plan} />
      <WeekCard week={overview.week} />
      <OverdueCard overdue={overview.overdue} />
      <ProgressCard overview={overview} />
    </div>
  );
}
