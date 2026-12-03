import { useQuery } from "@tanstack/react-query";
import { Archive, ArchiveRestore, ArrowDown, ArrowUp, ChevronRight, Eye, FilePlus2, FileText, Pencil, Plus } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, Navigate, useNavigate, useParams, useSearchParams } from "react-router";
import { IconButton } from "../components/Checklist";
import { MarkdownView } from "../components/Markdown";
import { Badge, Button, DeleteButton, Empty, ErrorNote, Loaded, PageHeader, useAction } from "../components/ui";
import { api, queryString } from "../lib/api";
import { formatDateTime } from "../lib/format";
import { ancestors, buildTree, descendantIds, linkWikiTitles, swapOrder, toggleTaskLine, type TreeNode } from "../lib/notes";
import type { Note, NoteSummary } from "../lib/types";

function useNotes(archived = false) {
  return useQuery({ queryKey: ["notes", { archived }], queryFn: () => api.get<NoteSummary[]>(`/notes${queryString({ archived: archived || undefined })}`) });
}

/** Cria uma página e abre o editor nela. */
function useCreateNote() {
  const navigate = useNavigate();
  return useAction(
    async ({ title, parent_id = null }: { title: string; parent_id?: number | null }) => {
      const note = await api.post<Note>("/notes", { title, parent_id });
      navigate(`/caderno/${note.id}?editar=1`);
    },
  );
}

function TreeList({ nodes, activeId, depth = 0 }: { nodes: TreeNode<NoteSummary>[]; activeId: number | null; depth?: number }) {
  return (
    <ul className={depth ? "ml-3 border-l border-line pl-2" : ""}>
      {nodes.map((node) => (
        <TreeItem key={node.note.id} node={node} activeId={activeId} depth={depth} />
      ))}
    </ul>
  );
}

function TreeItem({ node, activeId, depth }: { node: TreeNode<NoteSummary>; activeId: number | null; depth: number }) {
  // Abre sozinho o ramo que contém a página aberta.
  const containsActive = (item: TreeNode<NoteSummary>): boolean => item.note.id === activeId || item.children.some(containsActive);
  const [open, setOpen] = useState(depth === 0 || containsActive(node));
  useEffect(() => {
    if (containsActive(node)) setOpen(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeId]);
  const active = node.note.id === activeId;
  return (
    <li>
      <div className={`flex items-center rounded-lg ${active ? "bg-accent text-on-accent" : "hover:bg-raised"}`}>
        {node.children.length > 0 ? (
          <button type="button" aria-label={open ? "Recolher" : "Expandir"} aria-expanded={open} onClick={() => setOpen(!open)} className="p-1 opacity-70">
            <ChevronRight size={14} className={`transition-transform ${open ? "rotate-90" : ""}`} />
          </button>
        ) : (
          <span className="w-[22px]" />
        )}
        <Link to={`/caderno/${node.note.id}`} className="flex min-w-0 flex-1 items-center gap-1.5 py-1.5 pr-2 text-[14px]" aria-current={active ? "page" : undefined}>
          <span aria-hidden="true">{node.note.icon ?? <FileText size={14} className="opacity-60" />}</span>
          <span className="truncate">{node.note.title}</span>
        </Link>
      </div>
      {open && node.children.length > 0 && <TreeList nodes={node.children} activeId={activeId} depth={depth + 1} />}
    </li>
  );
}

function Sidebar({ activeId }: { activeId: number | null }) {
  const [term, setTerm] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const notes = useNotes();
  const archived = useNotes(true);
  const search = useQuery({
    queryKey: ["notes", "search", term.trim()],
    queryFn: () => api.get<NoteSummary[]>(`/notes${queryString({ q: term.trim() })}`),
    enabled: term.trim().length > 0,
  });
  const create = useCreateNote();
  const tree = useMemo(() => buildTree(notes.data ?? []), [notes.data]);

  return (
    <div className="space-y-3">
      <Button variant="primary" className="w-full" onClick={() => create.mutate({ title: "Sem título" })} disabled={create.isPending}>
        <Plus size={15} /> Nova página
      </Button>
      <ErrorNote error={create.error} />
      <input type="search" className="control" placeholder="Buscar no Caderno" aria-label="Buscar no Caderno" value={term} onChange={(event) => setTerm(event.target.value)} />
      {term.trim() ? (
        <Loaded query={search}>
          {(results) =>
            results.length === 0 ? (
              <p className="px-1 text-[14px] text-muted">Nada encontrado.</p>
            ) : (
              <ul className="space-y-1">
                {results.map((note) => (
                  <li key={note.id}>
                    <Link to={`/caderno/${note.id}`} className="block rounded-lg px-2 py-1.5 hover:bg-raised">
                      <span className="block text-[14px] font-medium">{note.title}</span>
                      {note.snippet && <span className="block text-[12px] text-muted">{note.snippet}</span>}
                    </Link>
                  </li>
                ))}
              </ul>
            )
          }
        </Loaded>
      ) : (
        <Loaded query={notes}>{() => (tree.length === 0 ? <p className="px-1 text-[14px] text-muted">Nenhuma página ainda.</p> : <TreeList nodes={tree} activeId={activeId} />)}</Loaded>
      )}
      {(archived.data?.length ?? 0) > 0 && (
        <div className="border-t border-line pt-2">
          <button type="button" className="tag flex items-center gap-1 px-1 text-muted hover:text-ink" aria-expanded={showArchived} onClick={() => setShowArchived(!showArchived)}>
            <ChevronRight size={12} className={showArchived ? "rotate-90" : ""} /> Arquivadas ({archived.data?.length})
          </button>
          {showArchived && (
            <ul className="mt-1">
              {archived.data?.map((note) => (
                <li key={note.id}>
                  <Link to={`/caderno/${note.id}`} className="block truncate rounded-lg px-2 py-1 text-[14px] text-muted hover:bg-raised">
                    {note.title}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

function NoteView({ id }: { id: number }) {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const editing = params.get("editar") === "1";
  const query = useQuery({ queryKey: ["notes", id], queryFn: () => api.get<Note>(`/notes/${id}`) });
  const notes = useNotes();
  const all = notes.data ?? [];
  const [draft, setDraft] = useState<string | null>(null);
  const save = useAction((changes: Partial<Note>) => api.patch<Note>(`/notes/${id}`, changes));
  const move = useAction((changes: { id: number; position: number }[]) => Promise.all(changes.map(({ id: noteId, position }) => api.patch(`/notes/${noteId}`, { position }))));
  const create = useCreateNote();
  const remove = useAction(
    () => api.delete(`/notes/${id}`),
    () => navigate(query.data?.parent_id ? `/caderno/${query.data.parent_id}` : "/caderno"),
  );

  // Ao trocar de página, descarta o rascunho da anterior.
  useEffect(() => setDraft(null), [id]);

  const setEditing = (value: boolean) => {
    const next = new URLSearchParams(params);
    if (value) next.set("editar", "1");
    else next.delete("editar");
    setParams(next, { replace: true });
  };

  return (
    <Loaded query={query}>
      {(note) => {
        const body = draft ?? note.body;
        const dirty = draft !== null && draft !== note.body;
        const path = ancestors(note.id, all);
        const siblings = all.filter((item) => item.parent_id === note.parent_id);
        const index = siblings.findIndex((item) => item.id === note.id);
        const children = all.filter((item) => item.parent_id === note.id);
        const blocked = descendantIds(note.id, all);
        const rendered = linkWikiTitles(body, all);
        const saveBody = () => save.mutate({ body }, { onSuccess: () => setDraft(null) });
        return (
          <article>
            <nav aria-label="Caminho" className="mb-2 flex flex-wrap items-center gap-1 text-[13px] text-muted">
              <Link to="/caderno" className="hover:text-ink">
                Caderno
              </Link>
              {path.map((item) => (
                <span key={item.id} className="flex items-center gap-1">
                  <ChevronRight size={12} />
                  <Link to={`/caderno/${item.id}`} className="hover:text-ink">
                    {item.title}
                  </Link>
                </span>
              ))}
            </nav>
            <div className="mb-4 flex flex-wrap items-start gap-3 border-b border-line-strong pb-4">
              <input
                key={`icon-${note.id}-${note.icon}`}
                className="control !w-14 text-center text-[22px]"
                defaultValue={note.icon ?? ""}
                placeholder="📄"
                maxLength={16}
                aria-label="Ícone da página"
                onBlur={(event) => {
                  const value = event.target.value.trim() || null;
                  if (value !== note.icon) save.mutate({ icon: value });
                }}
              />
              <input
                key={`title-${note.id}-${note.title}`}
                className="font-serif min-w-0 flex-1 bg-transparent leading-tight outline-none focus-visible:underline"
                // Estilo direto: no celular, a regra global de 16px para campos venceria uma classe.
                style={{ fontSize: "clamp(30px, 7vw, 42px)" }}
                defaultValue={note.title}
                maxLength={200}
                aria-label="Título da página"
                onBlur={(event) => {
                  const value = event.target.value.trim();
                  if (value && value !== note.title) save.mutate({ title: value });
                  else event.target.value = note.title;
                }}
                onKeyDown={(event) => {
                  if (event.key === "Enter") event.currentTarget.blur();
                }}
              />
            </div>

            <div className="mb-4 flex flex-wrap items-center gap-1.5">
              {editing ? (
                <Button onClick={() => setEditing(false)}>
                  <Eye size={15} /> Ver
                </Button>
              ) : (
                <Button onClick={() => setEditing(true)}>
                  <Pencil size={15} /> Editar
                </Button>
              )}
              <Button onClick={() => create.mutate({ title: "Sem título", parent_id: note.id })}>
                <FilePlus2 size={15} /> Subpágina
              </Button>
              <select
                className="control !w-auto !py-1.5 text-[14px]"
                aria-label="Mover para dentro de"
                value={note.parent_id ?? ""}
                onChange={(event) => save.mutate({ parent_id: event.target.value ? Number(event.target.value) : null })}
              >
                <option value="">Mover para: raiz do Caderno</option>
                {all
                  .filter((item) => item.id !== note.id && !blocked.has(item.id))
                  .map((item) => (
                    <option key={item.id} value={item.id}>
                      Mover para: {item.title}
                    </option>
                  ))}
              </select>
              <IconButton label="Subir entre as irmãs" disabled={index <= 0} onClick={() => move.mutate(swapOrder(siblings, index, -1))}>
                <ArrowUp size={15} />
              </IconButton>
              <IconButton label="Descer entre as irmãs" disabled={index < 0 || index >= siblings.length - 1} onClick={() => move.mutate(swapOrder(siblings, index, 1))}>
                <ArrowDown size={15} />
              </IconButton>
              {note.archived ? (
                <Button onClick={() => save.mutate({ archived: false })}>
                  <ArchiveRestore size={15} /> Restaurar
                </Button>
              ) : (
                <Button onClick={() => save.mutate({ archived: true })}>
                  <Archive size={15} /> Arquivar
                </Button>
              )}
              <DeleteButton onConfirm={() => remove.mutate()} />
              {note.archived && <Badge>Arquivada</Badge>}
              <span className="ml-auto text-[12px] text-faint">Editada {formatDateTime(note.updated_at)}</span>
            </div>
            <ErrorNote error={save.error ?? move.error ?? create.error ?? remove.error} />

            {editing ? (
              <div className="grid gap-4 xl:grid-cols-2">
                <div>
                  <textarea
                    className="control min-h-[60vh] font-mono text-[14px] leading-relaxed"
                    value={body}
                    onChange={(event) => setDraft(event.target.value)}
                    aria-label="Texto da página em Markdown"
                    maxLength={200000}
                    onKeyDown={(event) => {
                      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
                        event.preventDefault();
                        saveBody();
                      }
                    }}
                  />
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <Button variant="primary" keys="Alt+S" disabled={!dirty || save.isPending} onClick={saveBody}>
                      Salvar
                    </Button>
                    {dirty && (
                      <Button onClick={() => setDraft(null)}>Descartar alterações</Button>
                    )}
                    <span className="text-[12px] text-faint">
                      {dirty ? "Alterações não salvas. " : ""}Markdown: # título, - lista, - [ ] tarefa, | tabela |, ``` código ```, [[Outra página]].
                    </span>
                  </div>
                </div>
                <div className="hidden rounded-2xl border border-dashed border-line-strong p-4 xl:block">
                  <p className="tag mb-3 text-faint">Pré-visualização</p>
                  <MarkdownView source={rendered} />
                </div>
              </div>
            ) : body.trim() ? (
              <MarkdownView
                source={rendered}
                onToggleTask={(line) => save.mutate({ body: toggleTaskLine(note.body, line) })}
                onCreatePage={(title) => create.mutate({ title, parent_id: note.parent_id })}
              />
            ) : (
              <Empty action={<Button onClick={() => setEditing(true)}>Escrever</Button>}>Página vazia.</Empty>
            )}

            {children.length > 0 && (
              <section className="mt-8 border-t border-line pt-4">
                <h2 className="tag mb-2 text-faint">Subpáginas</h2>
                <ul className="grid gap-2 sm:grid-cols-2">
                  {children.map((child) => (
                    <li key={child.id}>
                      <Link to={`/caderno/${child.id}`} className="card flex items-center gap-2 px-3 py-2 hover:border-ink">
                        <span aria-hidden="true">{child.icon ?? <FileText size={14} />}</span>
                        <span className="truncate">{child.title}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </article>
        );
      }}
    </Loaded>
  );
}

/**
 * /caderno/nova?titulo=X: pede confirmação antes de criar. Criar só por abrir o endereço
 * deixaria um link enviado por outra pessoa criar páginas na sua conta.
 */
function NewFromLink() {
  const [params] = useSearchParams();
  const create = useCreateNote();
  const title = (params.get("titulo") ?? "").trim().slice(0, 200) || "Sem título";
  return (
    <div className="max-w-lg">
      <PageHeader title="Nova página" />
      <p className="mb-4">
        Criar a página <strong>{title}</strong> no Caderno?
      </p>
      <ErrorNote error={create.error} />
      <div className="mt-3 flex gap-2">
        <Button variant="primary" disabled={create.isPending} onClick={() => create.mutate({ title })}>
          Criar página
        </Button>
        <Link to="/caderno" className="btn">
          Cancelar
        </Link>
      </div>
    </div>
  );
}

export function NotebookPage() {
  const params = useParams();
  const raw = params.id;
  if (raw === "nova") return <NewFromLink />;
  const id = raw ? Number(raw) : null;
  if (raw && !Number.isInteger(id)) return <Navigate to="/caderno" replace />;
  return (
    <>
      {!id && <PageHeader title="Caderno" description="Anotações em Markdown com subpáginas, tarefas e links entre páginas. Use [[Título]] para ligar uma página a outra." />}
      <div className="grid gap-6 lg:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="hidden lg:block">
          <div className="sticky top-[88px] max-h-[calc(100vh-200px)] overflow-y-auto pr-1">
            <Sidebar activeId={id} />
          </div>
        </aside>
        <details className="card p-3 lg:hidden" open={!id}>
          <summary className="tag cursor-pointer text-muted">Páginas do Caderno</summary>
          <div className="mt-3">
            <Sidebar activeId={id} />
          </div>
        </details>
        <div className="min-w-0">{id ? <NoteView id={id} /> : <Empty>Escolha uma página à esquerda ou crie uma nova.</Empty>}</div>
      </div>
    </>
  );
}
