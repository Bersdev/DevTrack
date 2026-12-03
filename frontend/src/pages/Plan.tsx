import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Badge, Button, Card, DeleteButton, Empty, ErrorNote, Loaded, Modal, PageHeader, Progress, SectionTitle, SelectField, TextArea, TextField, useAction } from "../components/ui";
import { api } from "../lib/api";
import { formValues, formatDate, formatMinutes } from "../lib/format";
import { PHASE_STATUS, PIPELINE, PIPELINE_STATUS, options } from "../lib/labels";
import { PIPELINES, boardByPipeline, readingOrder } from "../lib/plan";
import { MarkdownView } from "../components/Markdown";
import type { HourTarget, HoursWeek, Phase, Pipeline, PipelineItem } from "../lib/types";

export function usePhases() {
  return useQuery({ queryKey: ["phases"], queryFn: () => api.get<Phase[]>("/planning/phases") });
}

/** Seletor de fase reaproveitado nos formulários de curso, projeto, item e post. */
export function PhaseSelect({ value }: { value: number | null | undefined }) {
  const phases = usePhases();
  return (
    <SelectField
      label="Fase"
      name="phase_id"
      defaultValue={value ?? ""}
      allowEmpty="Sem fase"
      choices={(phases.data ?? []).map((phase) => [String(phase.id), `${phase.number} · ${phase.name}`])}
    />
  );
}

function period(start: string | null, end: string | null): string | null {
  if (start && end) return `${formatDate(start)} a ${formatDate(end)}`;
  if (start) return `desde ${formatDate(start)}`;
  if (end) return `até ${formatDate(end)}`;
  return null;
}

// ---------- fases ----------

function PhaseForm({ phase, onDone }: { phase?: Phase; onDone: () => void }) {
  const save = useAction((values: Record<string, unknown>) => (phase ? api.patch(`/planning/phases/${phase.id}`, values) : api.post("/planning/phases", values)), onDone);
  return (
    <form
      className="space-y-3"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        save.mutate(formValues(new FormData(event.currentTarget)));
      }}
    >
      <div className="grid gap-3 sm:grid-cols-[120px_1fr]">
        <TextField label="Número" name="number" defaultValue={phase?.number} placeholder="A" required maxLength={10} />
        <TextField label="Nome" name="name" defaultValue={phase?.name} placeholder="CS50" required />
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <TextField label="Início" name="start_date" type="date" defaultValue={phase?.start_date ?? ""} />
        <TextField label="Fim" name="end_date" type="date" defaultValue={phase?.end_date ?? ""} />
        <SelectField label="Status" name="status" defaultValue={phase?.status ?? "not_started"} choices={options(PHASE_STATUS)} />
      </div>
      <TextArea label="Objetivo" name="objective" defaultValue={phase?.objective ?? ""} />
      <TextArea label="Entrega" name="deliverable" defaultValue={phase?.deliverable ?? ""} />
      <TextArea label="Pronto quando" name="done_when" defaultValue={phase?.done_when ?? ""} />
      <ErrorNote error={save.error} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        Salvar fase
      </Button>
    </form>
  );
}

function Phases() {
  const [editing, setEditing] = useState<Phase | "new" | null>(null);
  const query = usePhases();
  const remove = useAction((id: number) => api.delete(`/planning/phases/${id}`));
  return (
    <section className="mb-10">
      <SectionTitle action={<Button variant="primary" onClick={() => setEditing("new")}>Nova fase</Button>}>Fases</SectionTitle>
      <Loaded query={query}>
        {(phases) =>
          phases.length === 0 ? (
            <Empty>Divida o plano em fases, com período, objetivo, entrega e o critério de “pronto”.</Empty>
          ) : (
            <ol className="divide-y divide-line border-y border-line">
              {phases.map((phase) => (
                <li key={phase.id} className="flex flex-wrap items-start justify-between gap-3 py-3">
                  <div className="min-w-0 max-w-[70ch]">
                    <h3 className="font-medium">
                      <span className="num mr-2 text-accent-ink">{phase.number}</span>
                      {phase.name}
                    </h3>
                    <p className="text-sm text-muted">
                      {[period(phase.start_date, phase.end_date), phase.duration_days && `${phase.duration_days} dias`].filter(Boolean).join(" · ") || "Sem período"}
                    </p>
                    {phase.objective && <p className="mt-1 text-sm">{phase.objective}</p>}
                    {phase.deliverable && <p className="text-sm text-muted">Entrega: {phase.deliverable}</p>}
                    {phase.done_when && <p className="text-sm text-muted">Pronto quando: {phase.done_when}</p>}
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge tone={phase.status === "done" ? "ok" : phase.status === "in_progress" ? "accent" : "neutral"}>{PHASE_STATUS[phase.status]}</Badge>
                    <Button onClick={() => setEditing(phase)}>Editar</Button>
                    <DeleteButton onConfirm={() => remove.mutate(phase.id)} />
                  </div>
                </li>
              ))}
            </ol>
          )
        }
      </Loaded>
      <ErrorNote error={remove.error} />
      {editing && (
        <Modal title={editing === "new" ? "Nova fase" : "Editar fase"} onClose={() => setEditing(null)}>
          <PhaseForm phase={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />
        </Modal>
      )}
    </section>
  );
}

// ---------- pipelines ----------

function PipelineForm({ item, pipeline, onDone }: { item?: PipelineItem; pipeline: Pipeline; onDone: () => void }) {
  const [kind, setKind] = useState<Pipeline>(item?.pipeline ?? pipeline);
  const save = useAction((values: Record<string, unknown>) => (item ? api.patch(`/planning/pipeline/${item.id}`, values) : api.post("/planning/pipeline", values)), onDone);
  const free = kind === "free_study";
  return (
    <form
      className="space-y-3"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        save.mutate(formValues(new FormData(event.currentTarget), { numbers: ["phase_id"] }));
      }}
    >
      <TextField label="Título" name="title" defaultValue={item?.title} required />
      <div className="grid gap-3 sm:grid-cols-2">
        <SelectField label="Pipeline" name="pipeline" value={kind} onChange={(event) => setKind(event.target.value as Pipeline)} choices={options(PIPELINE)} />
        <SelectField label="Status" name="status" defaultValue={item?.status ?? "planned"} choices={options(PIPELINE_STATUS)} />
      </div>
      {free ? (
        <p className="text-sm text-faint">Estudo livre não tem entrega nem datas.</p>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2">
            <TextField label="Início" name="start_date" type="date" defaultValue={item?.start_date ?? ""} />
            <TextField label="Fim" name="end_date" type="date" defaultValue={item?.end_date ?? ""} />
          </div>
          <TextArea label="Entrega" name="deliverable" defaultValue={item?.deliverable ?? ""} />
        </>
      )}
      <PhaseSelect value={item?.phase_id} />
      <TextArea label="Notas" name="notes" defaultValue={item?.notes ?? ""} />
      <ErrorNote error={save.error} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        Salvar item
      </Button>
    </form>
  );
}

function PipelineCard({ item, order, onEdit }: { item: PipelineItem; order?: number; onEdit: () => void }) {
  const change = useAction((values: Record<string, unknown>) => api.patch(`/planning/pipeline/${item.id}`, values));
  const next = item.status === "planned" ? "active" : item.status === "active" ? "done" : null;
  return (
    <li className={`rounded-xl border border-line bg-surface p-3 ${item.status === "active" ? "border-accent" : ""} ${item.status === "done" ? "opacity-70" : ""}`}>
      <div className="flex items-start justify-between gap-2">
        <p className="min-w-0 font-medium wrap-anywhere">
          {order !== undefined && <span className="mr-1.5 font-mono text-xs text-faint">{order}.</span>}
          {item.title}
        </p>
        <Badge tone={item.status === "active" ? "accent" : item.status === "done" ? "ok" : "neutral"}>{PIPELINE_STATUS[item.status]}</Badge>
      </div>
      {period(item.start_date, item.end_date) && <p className="text-xs text-muted">{period(item.start_date, item.end_date)}</p>}
      {item.deliverable && <p className="mt-1 text-xs text-muted">Entrega: {item.deliverable}</p>}
      {item.notes && (
        // Observações em Markdown: "Combina com", links (abrem em outra aba) e listas.
        <div className="pipeline-notes mt-1 text-xs text-muted">
          <MarkdownView source={item.notes} />
        </div>
      )}
      <div className="mt-2 flex flex-wrap gap-1.5">
        {next && (
          <Button onClick={() => change.mutate({ status: next })} disabled={change.isPending}>
            {next === "active" ? "Ativar" : "Concluir"}
          </Button>
        )}
        <Button onClick={onEdit}>Editar</Button>
        <Button onClick={() => change.mutate({ archived: true })}>Arquivar</Button>
      </div>
      <ErrorNote error={change.error} />
    </li>
  );
}

function Pipelines() {
  const [editing, setEditing] = useState<{ item?: PipelineItem; pipeline: Pipeline } | null>(null);
  const query = useQuery({ queryKey: ["pipeline"], queryFn: () => api.get<PipelineItem[]>("/planning/pipeline") });
  return (
    <section className="mb-10">
      <SectionTitle>Pipelines</SectionTitle>
      <p className="mb-3 max-w-[70ch] text-sm text-muted">Um item ativo por pipeline. Para ativar o próximo, conclua o atual.</p>
      <Loaded query={query}>
        {(items) => {
          const board = boardByPipeline(items);
          const order = readingOrder(items);
          return (
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
              {PIPELINES.map((pipeline) => (
                <Card key={pipeline} title={`${PIPELINE[pipeline]} (${board[pipeline].length})`} action={<Button onClick={() => setEditing({ pipeline })}>Novo</Button>}>
                  {board[pipeline].length === 0 ? (
                    <p className="text-sm text-faint">Vazio.</p>
                  ) : (
                    <ul className="space-y-2">
                      {board[pipeline].map((item) => (
                        <PipelineCard key={item.id} item={item} order={order.get(item.id)} onEdit={() => setEditing({ item, pipeline })} />
                      ))}
                    </ul>
                  )}
                </Card>
              ))}
            </div>
          );
        }}
      </Loaded>
      {editing && (
        <Modal title={editing.item ? "Editar item" : `Novo item em ${PIPELINE[editing.pipeline]}`} onClose={() => setEditing(null)}>
          <PipelineForm item={editing.item} pipeline={editing.pipeline} onDone={() => setEditing(null)} />
        </Modal>
      )}
    </section>
  );
}

// ---------- metas de horas ----------

export function HoursTable({ week }: { week: HoursWeek }) {
  if (week.rows.length === 0 && week.unassigned_minutes === 0) return <p className="text-sm text-faint">Nenhuma meta de horas nem sessão nesta semana.</p>;
  return (
    <ul className="space-y-2.5">
      {week.rows.map((row) => (
        <li key={row.activity}>
          <div className="flex justify-between gap-2 text-sm">
            <span>{row.activity}</span>
            <span className="num shrink-0 text-muted">
              {formatMinutes(row.logged_minutes)} de {formatMinutes(row.target_minutes)}
            </span>
          </div>
          <Progress value={row.target_minutes ? (row.logged_minutes / row.target_minutes) * 100 : 0} label={`Horas de ${row.activity}`} />
        </li>
      ))}
      {week.unassigned_minutes > 0 && <li className="text-sm text-faint">Sessões sem atividade: {formatMinutes(week.unassigned_minutes)}</li>}
    </ul>
  );
}

function TargetForm({ target, onDone }: { target?: HourTarget; onDone: () => void }) {
  const save = useAction(
    (values: Record<string, unknown>) => (target ? api.patch(`/planning/hour-targets/${target.id}`, values) : api.post("/planning/hour-targets", values)),
    onDone,
  );
  return (
    <form
      className="space-y-3"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const values = formValues(new FormData(event.currentTarget), { numbers: ["weekly_hours"] });
        const { weekly_hours, ...rest } = values;
        save.mutate({ ...rest, weekly_minutes: Math.round(Number(weekly_hours ?? 0) * 60) });
      }}
    >
      <TextField label="Atividade" name="activity" defaultValue={target?.activity} placeholder="CS50" required maxLength={60} hint="Use o mesmo nome no registro das sessões." />
      <div className="grid gap-3 sm:grid-cols-3">
        <TextField label="Horas por semana" name="weekly_hours" type="number" min={0} step={0.5} defaultValue={target ? target.weekly_minutes / 60 : ""} required />
        <TextField label="Vale de" name="start_date" type="date" defaultValue={target?.start_date ?? ""} />
        <TextField label="Até" name="end_date" type="date" defaultValue={target?.end_date ?? ""} />
      </div>
      <ErrorNote error={save.error} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        Salvar meta
      </Button>
    </form>
  );
}

function HourTargets() {
  const [editing, setEditing] = useState<HourTarget | "new" | null>(null);
  const targets = useQuery({ queryKey: ["hour-targets"], queryFn: () => api.get<HourTarget[]>("/planning/hour-targets") });
  const week = useQuery({ queryKey: ["hours"], queryFn: () => api.get<HoursWeek>("/planning/hours") });
  const remove = useAction((id: number) => api.delete(`/planning/hour-targets/${id}`));
  return (
    <section className="mb-10">
      <SectionTitle action={<Button variant="primary" onClick={() => setEditing("new")}>Nova meta de horas</Button>}>Metas de horas</SectionTitle>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Esta semana">
          <Loaded query={week}>{(data) => <HoursTable week={data} />}</Loaded>
        </Card>
        <Card title="Metas cadastradas">
          <Loaded query={targets}>
            {(items) =>
              items.length === 0 ? (
                <p className="text-sm text-faint">Cadastre quantas horas por semana quer dedicar a cada atividade. Uma meta pode valer só num período.</p>
              ) : (
                <ul className="divide-y divide-line">
                  {items.map((target) => (
                    <li key={target.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
                      <span>
                        {target.activity}: <span className="num">{formatMinutes(target.weekly_minutes)}</span>
                        {period(target.start_date, target.end_date) && <span className="text-faint"> · {period(target.start_date, target.end_date)}</span>}
                      </span>
                      <span className="flex gap-1.5">
                        <Button onClick={() => setEditing(target)}>Editar</Button>
                        <DeleteButton onConfirm={() => remove.mutate(target.id)} />
                      </span>
                    </li>
                  ))}
                </ul>
              )
            }
          </Loaded>
          <ErrorNote error={remove.error} />
        </Card>
      </div>
      {editing && (
        <Modal title={editing === "new" ? "Nova meta de horas" : "Editar meta de horas"} onClose={() => setEditing(null)}>
          <TargetForm target={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />
        </Modal>
      )}
    </section>
  );
}

export function PlanPage() {
  return (
    <>
      <PageHeader title="Plano" description="Fases do plano de estudos, o que está ativo em cada pipeline e as horas que você quer dedicar por semana." />
      <Phases />
      <Pipelines />
      <HourTargets />
    </>
  );
}
