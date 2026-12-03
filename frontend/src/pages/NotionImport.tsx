import { useState } from "react";
import { Link } from "react-router";
import { WEEK_STATUS } from "../components/CourseWeeks";
import { Badge, Button, Card, ErrorNote, PageHeader, useAction } from "../components/ui";
import { api } from "../lib/api";
import { formatDate } from "../lib/format";
import { parsePackage, type NotionPackage } from "../lib/notionImport";
import type { ImportCounts, NotionImportResult } from "../lib/types";

const LABELS: [keyof ImportCounts, string][] = [
  ["notes", "Páginas do Caderno"],
  ["courses", "Cursos"],
  ["weeks", "Semanas de curso"],
  ["checklist", "Itens de checklist"],
  ["phases", "Fases"],
  ["pipeline", "Itens de pipeline"],
  ["hour_targets", "Metas de horas"],
  ["projects", "Projetos"],
  ["posts", "Posts"],
  ["jobs", "Vagas"],
  ["goals", "Metas"],
];

function CountsTable({ result }: { result: NotionImportResult }) {
  return (
    <table className="w-full max-w-lg text-[14px]">
      <thead>
        <tr className="tag text-left text-faint">
          <th className="py-1.5 font-normal" />
          <th className="py-1.5 text-right font-normal">{result.dry_run ? "Seriam criados" : "Criados"}</th>
          <th className="py-1.5 text-right font-normal">Já existiam</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line border-t border-line">
        {LABELS.map(([key, label]) => (
          <tr key={key}>
            <td className="py-1.5">{label}</td>
            <td className="num py-1.5 text-right">{result.created[key]}</td>
            <td className="num py-1.5 text-right text-muted">{result.skipped[key]}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Fases, pipelines, posts, vagas, metas e projetos do pacote: uma lista de títulos por tipo. */
function PlanReview({ pkg }: { pkg: NotionPackage }) {
  const phaseByKey = new Map(pkg.phases.map((phase) => [phase.key, `${phase.number} · ${phase.name}`]));
  const groups: [string, string[]][] = [
    ["Fases", pkg.phases.map((p) => `${p.number} · ${p.name}${p.end_date ? ` (até ${formatDate(p.end_date)})` : ""}`)],
    ["Pipelines", pkg.pipeline.map((i) => `${i.title} · ${i.pipeline}${i.status === "active" ? " · ativo" : ""}${i.phase_key ? ` · fase ${phaseByKey.get(i.phase_key) ?? i.phase_key}` : ""}`)],
    ["Metas de horas", pkg.hour_targets.map((t) => `${t.activity}: ${t.weekly_minutes} min/semana${t.start_date ? ` desde ${formatDate(t.start_date)}` : ""}${t.end_date ? ` até ${formatDate(t.end_date)}` : ""}`)],
    ["Projetos", pkg.projects.map((p) => p.name)],
    ["Posts", pkg.posts.map((p) => `${p.title}${p.planned_date ? ` · ${formatDate(p.planned_date)}` : ""}`)],
    ["Vagas", pkg.jobs.map((j) => `${j.company} · ${j.role}`)],
    ["Metas", pkg.goals.map((g) => g.title)],
  ];
  return (
    <>
      {groups
        .filter(([, items]) => items.length > 0)
        .map(([title, items]) => (
          <Card key={title} title={`${title} (${items.length})`}>
            <ul className="max-h-60 space-y-1 overflow-y-auto text-[14px]">
              {items.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          </Card>
        ))}
    </>
  );
}

/** O que está no arquivo, para conferir com o Notion antes de importar. */
function PackageReview({ pkg }: { pkg: NotionPackage }) {
  const titleByKey = new Map(pkg.notes.map((note) => [note.key, note.title]));
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <Card title={`Páginas (${pkg.notes.length})`}>
        <ul className="max-h-[420px] space-y-1 overflow-y-auto text-[14px]">
          {pkg.notes.map((note) => (
            <li key={note.key}>
              <details>
                <summary className="cursor-pointer">
                  {note.icon ? `${note.icon} ` : ""}
                  {note.title}
                  {note.parent_key && <span className="text-faint"> · dentro de {titleByKey.get(note.parent_key) ?? note.parent_key}</span>}
                  <span className="text-faint"> · {(note.body ?? "").length} caracteres</span>
                </summary>
                <pre className="mt-1 max-h-60 overflow-auto whitespace-pre-wrap rounded-lg bg-raised p-2 text-[12px]">{note.body || "(vazia)"}</pre>
              </details>
            </li>
          ))}
        </ul>
      </Card>
      <div className="space-y-4">
        {pkg.courses.map((course) => (
          <Card key={course.title} title={`${course.title} · ${course.weeks?.length ?? 0} semanas`}>
            <ul className="space-y-1 text-[14px]">
              {(course.weeks ?? []).map((week) => (
                <li key={week.key} className="flex flex-wrap items-center gap-2">
                  <span className="min-w-[90px] font-medium">{week.label}</span>
                  <Badge tone={week.status === "done" ? "ok" : week.status === "in_progress" ? "accent" : "neutral"}>{WEEK_STATUS[week.status ?? "pending"]}</Badge>
                  <span className="text-muted">
                    {[week.lecture_done && "aula", week.pset_done && "problem set", week.reviewed && "revisão"].filter(Boolean).join(", ") || "sem marcas"}
                  </span>
                  {week.study_date && <span className="text-faint">· {formatDate(week.study_date)}</span>}
                  {week.note_key && <span className="text-faint">· página: {titleByKey.get(week.note_key)}</span>}
                </li>
              ))}
            </ul>
          </Card>
        ))}
        <PlanReview pkg={pkg} />
        {pkg.checklists.length > 0 && (
          <Card title={`Checklist (${pkg.checklists.length})`}>
            <ul className="space-y-1 text-[14px]">
              {pkg.checklists.map((item) => (
                <li key={item.key}>
                  {item.done ? "☑" : "☐"} {item.text} <span className="text-faint">· {item.scope.startsWith("week:") ? `semana de ${formatDate(item.scope.slice(5))}` : item.scope}</span>
                </li>
              ))}
            </ul>
          </Card>
        )}
      </div>
    </div>
  );
}

export function NotionImportPage() {
  const [text, setText] = useState("");
  const [fileName, setFileName] = useState<string | null>(null);
  const [result, setResult] = useState<NotionImportResult | null>(null);
  const parsed = text ? parsePackage(text) : null;
  const send = useAction(
    async (dryRun: boolean) => setResult(await api.post<NotionImportResult>("/imports/notion", { ...parsed?.pkg, dry_run: dryRun })),
  );

  return (
    <>
      <PageHeader
        title="Importar do Notion"
        description="Escolha o arquivo JSON com as páginas, os cursos, a checklist, as fases, os pipelines, os posts, as vagas e as metas. Primeiro confira; nada é gravado até você clicar em Importar. Repetir a importação não duplica nada: o que já existe é pulado e não é sobrescrito."
      />
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <label className="btn cursor-pointer">
          Escolher arquivo .json
          <input
            type="file"
            accept="application/json,.json"
            className="sr-only"
            onChange={async (event) => {
              const file = event.target.files?.[0];
              if (!file) return;
              setFileName(file.name);
              setResult(null);
              send.reset();
              setText(await file.text());
            }}
          />
        </label>
        {fileName && <span className="text-[14px] text-muted">{fileName}</span>}
      </div>
      {parsed?.error && <ErrorNote error={new Error(parsed.error)} />}
      {parsed?.pkg && (
        <div className="space-y-5">
          <PackageReview pkg={parsed.pkg} />
          <Card title="Importação">
            <div className="flex flex-wrap gap-2">
              <Button onClick={() => send.mutate(true)} disabled={send.isPending}>
                Conferir sem salvar
              </Button>
              <Button variant="primary" onClick={() => send.mutate(false)} disabled={send.isPending || !result?.dry_run}>
                Importar
              </Button>
            </div>
            {!result && <p className="mt-2 text-[13px] text-faint">Clique em “Conferir sem salvar” para ver o que seria criado. O botão Importar libera depois disso.</p>}
            <div className="mt-4">
              <ErrorNote error={send.error} />
              {result && (
                <>
                  <p className={`mb-2 font-medium ${result.dry_run ? "" : "text-ok"}`}>
                    {result.dry_run ? "Conferência: nada foi gravado ainda." : "Importação concluída."}
                  </p>
                  <CountsTable result={result} />
                  {!result.dry_run && (
                    <p className="mt-3 flex flex-wrap gap-3 text-[14px]">
                      <Link to="/caderno" className="text-accent-ink underline">
                        Abrir o Caderno
                      </Link>
                      <Link to="/aulas" className="text-accent-ink underline">
                        Ver os cursos e as semanas
                      </Link>
                      <Link to="/cronograma" className="text-accent-ink underline">
                        Ver a checklist da semana
                      </Link>
                    </p>
                  )}
                </>
              )}
            </div>
          </Card>
        </div>
      )}
    </>
  );
}
