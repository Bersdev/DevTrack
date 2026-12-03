import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, FilePlus2, NotebookText, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api } from "../lib/api";
import { swapOrder, weekMarks } from "../lib/notes";
import type { CourseWeek, Note, WeekStatus } from "../lib/types";
import { IconButton } from "./Checklist";
import { Badge, Button, Card, ErrorNote, Loaded, useAction } from "./ui";

export const WEEK_STATUS: Record<WeekStatus, string> = {
  pending: "Não iniciada",
  in_progress: "Em andamento",
  done: "Concluída",
};

const MARKS: [keyof Pick<CourseWeek, "lecture_done" | "pset_done" | "reviewed">, string][] = [
  ["lecture_done", "Aula"],
  ["pset_done", "Problem set"],
  ["reviewed", "Revisão"],
];

/** Acompanhamento semana a semana de um curso: data de estudo, status e as três marcas. */
export function CourseWeeks({ courseId }: { courseId: number }) {
  const query = useQuery({ queryKey: ["weeks", courseId], queryFn: () => api.get<CourseWeek[]>(`/courses/${courseId}/weeks`) });
  const [label, setLabel] = useState("");
  const add = useAction((value: string) => api.post(`/courses/${courseId}/weeks`, { label: value }), () => setLabel(""));
  const update = useAction(({ id, ...changes }: { id: number } & Partial<CourseWeek>) => api.patch(`/weeks/${id}`, changes));
  const move = useAction((changes: { id: number; position: number }[]) => Promise.all(changes.map(({ id, position }) => api.patch(`/weeks/${id}`, { position }))));
  const remove = useAction((id: number) => api.delete(`/weeks/${id}`));
  // Cria a página da semana no Caderno e a liga à semana.
  const createNote = useAction(async (week: CourseWeek) => {
    const note = await api.post<Note>("/notes", { title: week.label });
    await api.patch(`/weeks/${week.id}`, { note_id: note.id });
  });

  return (
    <Card
      title="Semanas do curso"
      action={
        query.data && query.data.length > 0 ? (
          <span className="num text-[13px] text-muted">
            {query.data.filter((week) => week.status === "done").length}/{query.data.length} concluídas
          </span>
        ) : undefined
      }
    >
      <ErrorNote error={add.error ?? update.error ?? move.error ?? remove.error ?? createNote.error} />
      <Loaded query={query}>
        {(weeks) =>
          weeks.length === 0 ? (
            <p className="text-[14px] text-muted">Divida o curso em semanas para marcar aula, problem set e revisão de cada uma.</p>
          ) : (
            <div className="-mx-2 overflow-x-auto">
              <table className="w-full min-w-[720px] text-[14px]">
                <thead>
                  <tr className="tag text-left text-faint">
                    <th className="px-2 py-1.5 font-normal">Semana</th>
                    <th className="px-2 py-1.5 font-normal">Data de estudo</th>
                    <th className="px-2 py-1.5 font-normal">Status</th>
                    {MARKS.map(([, text]) => (
                      <th key={text} className="px-2 py-1.5 text-center font-normal">
                        {text}
                      </th>
                    ))}
                    <th className="px-2 py-1.5" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-line border-t border-line">
                  {weeks.map((week, index) => (
                    <tr key={week.id} className={week.status === "in_progress" ? "bg-raised/60" : ""}>
                      <td className="px-2 py-1.5">
                        <span className="flex items-center gap-2">
                          <span className="font-medium">{week.label}</span>
                          {weekMarks(week) === 3 && <Badge tone="ok">3/3</Badge>}
                          {week.note_id ? (
                            <Link to={`/caderno/${week.note_id}`} className="text-accent-ink" aria-label={`Abrir anotações de ${week.label}`} title="Abrir anotações">
                              <NotebookText size={15} />
                            </Link>
                          ) : (
                            <IconButton label={`Criar página de ${week.label} no Caderno`} onClick={() => createNote.mutate(week)}>
                              <FilePlus2 size={14} />
                            </IconButton>
                          )}
                        </span>
                      </td>
                      <td className="px-2 py-1.5">
                        <input
                          type="date"
                          className="control !w-auto !py-1"
                          aria-label={`Data de estudo de ${week.label}`}
                          value={week.study_date ?? ""}
                          onChange={(event) => update.mutate({ id: week.id, study_date: event.target.value || null })}
                        />
                      </td>
                      <td className="px-2 py-1.5">
                        <select
                          className="control !w-auto !py-1"
                          aria-label={`Status de ${week.label}`}
                          value={week.status}
                          onChange={(event) => update.mutate({ id: week.id, status: event.target.value as WeekStatus })}
                        >
                          {Object.entries(WEEK_STATUS).map(([value, text]) => (
                            <option key={value} value={value}>
                              {text}
                            </option>
                          ))}
                        </select>
                      </td>
                      {MARKS.map(([field, text]) => (
                        <td key={field} className="px-2 py-1.5 text-center">
                          <input
                            type="checkbox"
                            className="size-4 cursor-pointer accent-[var(--accent)]"
                            aria-label={`${text} de ${week.label}`}
                            checked={week[field]}
                            onChange={() => update.mutate({ id: week.id, [field]: !week[field] })}
                          />
                        </td>
                      ))}
                      <td className="px-2 py-1.5">
                        <span className="flex justify-end gap-0.5">
                          <IconButton label="Subir" disabled={index === 0} onClick={() => move.mutate(swapOrder(weeks, index, -1))}>
                            <ArrowUp size={14} />
                          </IconButton>
                          <IconButton label="Descer" disabled={index === weeks.length - 1} onClick={() => move.mutate(swapOrder(weeks, index, 1))}>
                            <ArrowDown size={14} />
                          </IconButton>
                          <IconButton
                            label={`Excluir ${week.label}`}
                            onClick={() => {
                              if (window.confirm(`Excluir "${week.label}"? As anotações no Caderno continuam.`)) remove.mutate(week.id);
                            }}
                          >
                            <Trash2 size={14} />
                          </IconButton>
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
      </Loaded>
      <form
        className="mt-3 flex max-w-md gap-2"
        onSubmit={(event: FormEvent) => {
          event.preventDefault();
          if (label.trim()) add.mutate(label.trim());
        }}
      >
        <input className="control" placeholder="Week 3" value={label} maxLength={200} onChange={(event) => setLabel(event.target.value)} aria-label="Nome da nova semana" />
        <Button type="submit" disabled={add.isPending || !label.trim()}>
          Adicionar semana
        </Button>
      </form>
    </Card>
  );
}
