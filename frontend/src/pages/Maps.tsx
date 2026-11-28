import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, FileUp, List, Minus, Plus, Upload } from "lucide-react";
import { useMemo, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { RoadmapCanvas } from "../components/RoadmapCanvas";
import { Badge, Button, DeleteButton, Empty, ErrorNote, Loaded, Modal, PageHeader, Progress, TextField, useAction } from "../components/ui";
import { api } from "../lib/api";
import { decodeCsv } from "../lib/csv";
import { STATUS_LABEL, type NodeStatus } from "../lib/maps";
import type { RoadmapMapDetail, RoadmapMapSummary } from "../lib/types";

const MAX_FILE_BYTES = 2_000_000;
const SOURCE: Record<RoadmapMapSummary["source"], string> = {
  roadmapsh: "roadmap.sh",
  outline: "Texto em tópicos",
  csv: "CSV",
  path: "De uma lista",
};

const OUTLINE_EXAMPLE = `# Back-end com Python
## Fundamentos
- Variáveis e tipos
- Funções
- Listas e dicionários
## Web
- HTTP
- FastAPI
## Deploy
- Docker
- Vercel`;

function ImportForm({ onDone }: { onDone: (id: number) => void }) {
  const [text, setText] = useState("");
  const [fileError, setFileError] = useState<string | null>(null);
  const importMap = useAction(
    (values: { content: string; title: string | null }) => api.post<RoadmapMapDetail>("/maps/import", values),
    undefined,
  );

  async function pick(file: File | null) {
    setFileError(null);
    if (!file) return;
    if (file.size > MAX_FILE_BYTES) return setFileError("O arquivo pode ter até 2 MB.");
    setText(decodeCsv(await file.arrayBuffer()));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const title = String(new FormData(event.currentTarget).get("title") ?? "").trim();
    importMap.mutate({ content: text, title: title || null }, { onSuccess: (map) => onDone((map as RoadmapMapDetail).id) });
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <p className="text-[13px] text-muted">
        Aceita o <strong>JSON do roadmap.sh</strong> (o mapa sai idêntico), um <strong>texto em tópicos</strong> (<code>## Tópico</code> e <code>- subtópico</code>) ou um CSV de roadmap (colunas etapa, item).
      </p>
      <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-line-strong px-4 py-6 text-[13px] text-muted transition-colors hover:border-accent hover:text-ink">
        <FileUp size={18} /> Escolher arquivo (.json, .md, .txt ou .csv)
        <input type="file" accept=".json,.md,.txt,.csv,application/json,text/plain" className="sr-only" onChange={(event) => pick(event.target.files?.[0] ?? null)} />
      </label>
      {fileError && <p role="alert" className="text-sm text-danger">{fileError}</p>}
      <label className="block">
        <span className="mb-1.5 block text-[13px] font-medium text-muted">Ou cole o conteúdo aqui</span>
        <textarea className="control font-mono text-[12.5px]" rows={8} value={text} onChange={(event) => setText(event.target.value)} placeholder={OUTLINE_EXAMPLE} />
      </label>
      <TextField label="Nome do mapa (opcional)" name="title" maxLength={200} hint="Sem nome, vale o título do arquivo." />
      <details className="rounded-lg border border-line p-3 text-[12.5px] text-muted">
        <summary className="cursor-pointer text-ink">Como pegar o JSON de um roadmap do roadmap.sh</summary>
        <p className="mt-2">
          Abra no navegador <code>https://roadmap.sh/api/v1-official-roadmap/python</code> (troque <code>python</code> pelo nome do roadmap, como <code>backend</code> ou <code>react</code>), salve a página como <code>.json</code> (Ctrl+S) e escolha o arquivo aqui.
        </p>
      </details>
      <ErrorNote error={importMap.error} />
      <div className="flex justify-end">
        <Button variant="primary" type="submit" disabled={!text.trim() || importMap.isPending}>
          <Upload size={14} /> {importMap.isPending ? "Importando..." : "Importar mapa"}
        </Button>
      </div>
    </form>
  );
}

export function MapsPage() {
  const [importing, setImporting] = useState(false);
  const navigate = useNavigate();
  const query = useQuery({ queryKey: ["maps"], queryFn: () => api.get<RoadmapMapSummary[]>("/maps") });
  return (
    <>
      <PageHeader
        title="Roadmaps"
        description="Mapas de estudo no estilo do roadmap.sh: importe um arquivo ou gere de um texto e marque o que já aprendeu."
        action={
          <div className="flex flex-wrap gap-2">
            <Link to="/roadmaps/listas" className="inline-flex h-8 items-center gap-1.5 rounded-md border border-line bg-surface px-3 text-[13px] hover:border-line-strong hover:bg-raised">
              <List size={14} /> Minhas listas
            </Link>
            <Button variant="primary" onClick={() => setImporting(true)}>
              <Upload size={14} /> Importar mapa
            </Button>
          </div>
        }
      />
      {importing && (
        <Modal title="Importar mapa" onClose={() => setImporting(false)}>
          <ImportForm onDone={(id) => navigate(`/roadmaps/mapa/${id}`)} />
        </Modal>
      )}
      <Loaded query={query}>
        {(maps) =>
          maps.length === 0 ? (
            <Empty action={<Button variant="primary" onClick={() => setImporting(true)}>Importar meu primeiro mapa</Button>}>
              Nenhum mapa ainda. Importe o JSON de um roadmap do roadmap.sh ou cole uma lista de tópicos. Suas listas antigas continuam em “Minhas listas” e podem virar mapa.
            </Empty>
          ) : (
            <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
              {maps.map((map) => (
                <li key={map.id}>
                  <Link to={`/roadmaps/mapa/${map.id}`} className="group block rounded-2xl border border-line bg-surface p-5 transition-colors hover:border-line-strong">
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <Badge tone="accent">{SOURCE[map.source]}</Badge>
                      <span className="text-[12px] text-faint">{map.progress.total} tópicos</span>
                    </div>
                    <h2 className="text-[16px] font-[600] leading-snug group-hover:text-accent-ink">{map.title}</h2>
                    <div className="mt-4">
                      <Progress value={map.progress.percent} label={`Progresso de ${map.title}`} />
                    </div>
                    <p className="mt-2 text-[12px] text-muted">
                      {map.progress.done} concluídos · {map.progress.learning} estudando · {map.progress.percent}%
                    </p>
                  </Link>
                </li>
              ))}
            </ul>
          )
        }
      </Loaded>
    </>
  );
}

function NodePanel({ map, nodeId, onClose }: { map: RoadmapMapDetail; nodeId: string; onClose: () => void }) {
  const node = map.graph.nodes.find((item) => item.id === nodeId);
  const state = map.nodes_state.find((item) => item.id === nodeId);
  const status: NodeStatus = state?.status ?? "pending";
  const [notes, setNotes] = useState(state?.notes ?? "");
  const save = useAction((values: { status?: NodeStatus; notes?: string }) => api.put(`/maps/${map.id}/nodes/${nodeId}`, values));
  if (!node) return null;
  return (
    <aside aria-label={`Tópico ${node.label}`} className="rounded-2xl border border-line bg-surface p-4 lg:sticky lg:top-[76px]">
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-[16px] font-[650] leading-snug [overflow-wrap:anywhere]">{node.label}</h2>
        <button type="button" onClick={onClose} aria-label="Fechar painel" className="rounded p-1 text-faint hover:bg-raised hover:text-ink">
          ✕
        </button>
      </div>
      <div role="group" aria-label="Situação do tópico" className="mt-4 grid grid-cols-2 gap-2">
        {(Object.keys(STATUS_LABEL) as NodeStatus[]).map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={status === value}
            disabled={save.isPending}
            onClick={() => save.mutate({ status: value })}
            className={`h-9 rounded-lg border text-[13px] transition-colors ${status === value ? "border-accent bg-accent font-[600] text-on-accent" : "border-line text-muted hover:border-line-strong hover:text-ink"}`}
          >
            {STATUS_LABEL[value]}
          </button>
        ))}
      </div>
      <label className="mt-4 block">
        <span className="mb-1.5 block text-[12.5px] text-muted">Anotações</span>
        <textarea className="control" rows={5} value={notes} maxLength={5000} onChange={(event) => setNotes(event.target.value)} onBlur={() => notes !== (state?.notes ?? "") && save.mutate({ notes })} placeholder="O que você aprendeu, links, dúvidas..." />
      </label>
      <ErrorNote error={save.error} />
    </aside>
  );
}

export function MapViewPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [zoom, setZoom] = useState(() => (window.innerWidth < 768 ? 0.5 : 0.8));
  const [selected, setSelected] = useState<string | null>(null);
  const query = useQuery({ queryKey: ["maps", Number(id)], queryFn: () => api.get<RoadmapMapDetail>(`/maps/${id}`) });
  const remove = useAction(() => api.delete(`/maps/${id}`), () => navigate("/roadmaps"));
  const states = useMemo(() => Object.fromEntries((query.data?.nodes_state ?? []).map((row) => [row.id, row.status])), [query.data]);
  return (
    <Loaded query={query}>
      {(map) => (
        <>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-0">
              <Link to="/roadmaps" className="mb-1 inline-flex items-center gap-1 text-[12.5px] text-muted hover:text-ink">
                <ArrowLeft size={14} /> Todos os mapas
              </Link>
              <h1 className="text-[24px] font-[650] leading-tight tracking-[-0.02em] [overflow-wrap:anywhere]">{map.title}</h1>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <div className="min-w-[160px]">
                <p className="mb-1 text-right text-[12px] text-muted">{map.progress.done} de {map.progress.total} · {map.progress.percent}%</p>
                <Progress value={map.progress.percent} label="Progresso do mapa" />
              </div>
              <Button aria-label="Diminuir zoom" onClick={() => setZoom((value) => Math.max(0.3, +(value - 0.1).toFixed(2)))}>
                <Minus size={14} />
              </Button>
              <span className="w-10 text-center text-[12px] text-muted">{Math.round(zoom * 100)}%</span>
              <Button aria-label="Aumentar zoom" onClick={() => setZoom((value) => Math.min(2, +(value + 0.1).toFixed(2)))}>
                <Plus size={14} />
              </Button>
              <DeleteButton label="Excluir mapa" onConfirm={() => remove.mutate()} />
            </div>
          </div>
          <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px] text-muted" aria-label="Legenda">
            <span><i className="mr-1.5 inline-block size-3 rounded-sm border-2 border-black bg-[#ffff00] align-middle" />Tópico principal</span>
            <span><i className="mr-1.5 inline-block size-3 rounded-sm border-2 border-black bg-[#ffe599] align-middle" />Subtópico</span>
            <span><i className="mr-1.5 inline-block size-3 rounded-sm border-2 border-[#2b78e4] bg-white align-middle" />Estudando</span>
            <span><i className="mr-1.5 inline-block size-3 rounded-sm border-2 border-black bg-[#d4d4d4] align-middle" />Concluído</span>
            <span>Clique num tópico para marcar o progresso</span>
          </div>
          <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
            <div className="max-h-[calc(100vh-190px)] min-h-[420px] overflow-auto rounded-2xl border border-line bg-[#f8fafc] p-2">
              <div className="mx-auto w-fit">
                <RoadmapCanvas graph={map.graph} states={states} selectedId={selected} onSelect={setSelected} zoom={zoom} />
              </div>
            </div>
            {selected && <NodePanel key={selected} map={map} nodeId={selected} onClose={() => setSelected(null)} />}
          </div>
        </>
      )}
    </Loaded>
  );
}
