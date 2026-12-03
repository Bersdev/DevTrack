import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { Button, Loaded, PageHeader } from "../components/ui";
import { api, queryString } from "../lib/api";
import { today } from "../lib/format";
import { CALENDAR_KIND } from "../lib/labels";
import { eventsOn, monthGrid, monthTitle, shiftMonth } from "../lib/plan";
import type { CalendarEvent, CalendarKind } from "../lib/types";

const WEEKDAYS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"];

// Cada tipo de evento leva à tela onde ele é editado.
const LINKS: Record<CalendarKind, string> = {
  phase: "/plano",
  pipeline: "/plano",
  post: "/posts",
  task: "/tarefas",
  course_week: "/aulas",
};

const KIND_STYLE: Record<CalendarKind, string> = {
  phase: "border-accent text-accent-ink",
  pipeline: "border-line-strong",
  post: "border-ok text-ok",
  task: "border-line-strong text-muted",
  course_week: "border-line-strong italic",
};

function EventChip({ event }: { event: CalendarEvent }) {
  return (
    <li>
      <Link
        to={LINKS[event.kind]}
        title={`${CALENDAR_KIND[event.kind]}: ${event.title}`}
        className={`block truncate rounded-[5px] border px-1 text-[11px] leading-tight ${KIND_STYLE[event.kind]} ${event.done ? "line-through opacity-60" : ""}`}
      >
        {event.title}
      </Link>
    </li>
  );
}

export function CalendarPage() {
  const now = today();
  const [month, setMonth] = useState(now.slice(0, 7));
  const grid = monthGrid(month);
  const start = grid[0][0];
  const end = grid.at(-1)!.at(-1)!;
  const query = useQuery({
    queryKey: ["calendar", start, end],
    queryFn: () => api.get<CalendarEvent[]>(`/planning/calendar${queryString({ start, end })}`),
  });

  return (
    <>
      <PageHeader title="Calendário" description="Fases, itens dos pipelines, posts, tarefas e semanas dos cursos, mês a mês." />
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <Button aria-label="Mês anterior" onClick={() => setMonth(shiftMonth(month, -1))}>
          <ChevronLeft size={16} />
        </Button>
        <h2 className="min-w-[220px] text-center font-serif text-[28px] leading-none first-letter:uppercase">{monthTitle(month)}</h2>
        <Button aria-label="Próximo mês" onClick={() => setMonth(shiftMonth(month, 1))}>
          <ChevronRight size={16} />
        </Button>
        {month !== now.slice(0, 7) && <Button onClick={() => setMonth(now.slice(0, 7))}>Hoje</Button>}
      </div>
      <ul className="mb-3 flex flex-wrap gap-2 text-[12px]">
        {(Object.keys(CALENDAR_KIND) as CalendarKind[]).map((kind) => (
          <li key={kind} className={`rounded-[5px] border px-1.5 ${KIND_STYLE[kind]}`}>
            {CALENDAR_KIND[kind]}
          </li>
        ))}
      </ul>
      <Loaded query={query}>
        {(events) => (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] table-fixed border-collapse text-left">
              <thead>
                <tr className="tag text-faint">
                  {WEEKDAYS.map((day) => (
                    <th key={day} className="pb-1 font-normal">
                      {day}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {grid.map((week) => (
                  <tr key={week[0]}>
                    {week.map((day) => {
                      const items = eventsOn(events, day);
                      const outside = !day.startsWith(month);
                      return (
                        <td key={day} className={`h-24 border border-line p-1 align-top ${outside ? "bg-raised/50 text-faint" : ""}`}>
                          <span className={`num text-[12px] ${day === now ? "rounded-[4px] bg-accent px-1 text-on-accent" : ""}`}>{Number(day.slice(8))}</span>
                          <ul className="mt-0.5 space-y-0.5">
                            {items.slice(0, 4).map((event) => (
                              <EventChip key={`${event.kind}-${event.id}`} event={event} />
                            ))}
                            {items.length > 4 && <li className="text-[11px] text-faint">+{items.length - 4}</li>}
                          </ul>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Loaded>
    </>
  );
}
