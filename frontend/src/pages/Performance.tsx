import { useQuery } from "@tanstack/react-query";
import { ArrowDownRight, ArrowUpRight, Clock, Minus, PlayCircle, Timer } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router";
import { BarChart } from "../components/BarChart";
import { Card, Empty, Loaded, PageHeader } from "../components/ui";
import { api } from "../lib/api";
import { formatMinutes } from "../lib/format";
import { PERIODS, compareLabel, dailyPoints, periodLabel } from "../lib/performance";
import type { Performance } from "../lib/types";

function Stat({ icon, label, value, note }: { icon: ReactNode; label: string; value: string; note: ReactNode }) {
  return (
    <div className="flex gap-3.5 rounded-2xl border border-line bg-surface p-4">
      <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-accent/12 text-accent-ink" aria-hidden="true">
        {icon}
      </span>
      <div className="min-w-0">
        <p className="text-[12.5px] text-muted">{label}</p>
        <p className="mt-0.5 text-[24px] font-[680] leading-tight tracking-[-0.03em]">{value}</p>
        <div className="mt-1 text-[12px] text-faint">{note}</div>
      </div>
    </div>
  );
}

function Compare({ current, previous }: { current: number; previous: number }) {
  const label = compareLabel(current, previous);
  if (!label) return <>Sem registros no período</>;
  const Icon = label.tone === "up" ? ArrowUpRight : label.tone === "down" ? ArrowDownRight : Minus;
  return (
    <span className={`inline-flex items-center gap-1 ${label.tone === "up" ? "text-ok" : label.tone === "down" ? "text-danger" : ""}`}>
      <Icon size={13} /> {label.text}
    </span>
  );
}

function Content({ data, days }: { data: Performance; days: number }) {
  const max = Math.max(...data.by_technology.map((group) => group.minutes), 1);
  return (
    <>
      <div className="grid gap-3 sm:grid-cols-3">
        <Stat icon={<PlayCircle size={21} />} label="Vídeos assistidos" value={String(data.videos)} note={<Compare current={data.videos} previous={data.previous.videos} />} />
        <Stat icon={<Clock size={21} />} label="Tempo assistido" value={formatMinutes(data.minutes)} note={<Compare current={data.minutes} previous={data.previous.minutes} />} />
        <Stat icon={<Timer size={21} />} label="Sessões de estudo" value={formatMinutes(data.study_minutes)} note="Registradas em Estudos no período" />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-12">
        <Card title="Minutos assistidos" icon={<Clock size={15} />} className="xl:col-span-7">
          {data.videos === 0 ? (
            <Empty action={<Link to="/aulas" className="text-accent-ink underline">Abrir a Biblioteca</Link>}>
              Nenhum vídeo assistido nos últimos {periodLabel(days)}.
            </Empty>
          ) : (
            <BarChart
              title={`Minutos assistidos nos últimos ${periodLabel(days)}`}
              points={dailyPoints(data.daily, days)}
              tickEvery={days <= 7 ? 1 : days <= 31 ? 5 : 3}
            />
          )}
        </Card>
        <Card title="Por tecnologia" icon={<PlayCircle size={15} />} className="xl:col-span-5">
          {data.by_technology.length === 0 ? (
            <Empty>As tecnologias aparecem aqui quando você assistir vídeos.</Empty>
          ) : (
            <ul className="space-y-4">
              {data.by_technology.map((group) => (
                <li key={group.technology}>
                  <Link to={`/aulas?tecnologia=${encodeURIComponent(group.technology)}`} className="block">
                    <span className="flex items-baseline justify-between gap-3 text-[13.5px]">
                      <span className="truncate font-[560]">{group.technology}</span>
                      <span className="shrink-0 text-[12px] text-muted">
                        {group.videos} {group.videos === 1 ? "vídeo" : "vídeos"} · {formatMinutes(group.minutes)}
                      </span>
                    </span>
                    <span className="mt-1.5 block h-1.5 overflow-hidden rounded-full bg-raised">
                      <span className="block h-full rounded-full bg-chart" style={{ width: `${(group.minutes / max) * 100}%` }} />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </>
  );
}

export function PerformancePage() {
  const [days, setDays] = useState<number>(30);
  const query = useQuery({ queryKey: ["performance", days], queryFn: () => api.get<Performance>(`/library/performance?days=${days}`) });
  return (
    <>
      <PageHeader
        title="Desempenho"
        description="O que você assistiu e estudou, calculado dos seus registros reais, comparado ao período anterior."
        action={
          <div role="group" aria-label="Período" className="flex rounded-lg border border-line bg-surface p-0.5">
            {PERIODS.map((period) => (
              <button
                key={period}
                type="button"
                aria-pressed={days === period}
                onClick={() => setDays(period)}
                className={`rounded-md px-3 py-1.5 text-[12.5px] transition-colors ${days === period ? "bg-accent font-[600] text-on-accent" : "text-muted hover:text-ink"}`}
              >
                {periodLabel(period)}
              </button>
            ))}
          </div>
        }
      />
      <Loaded query={query}>{(data) => <Content data={data} days={days} />}</Loaded>
    </>
  );
}
