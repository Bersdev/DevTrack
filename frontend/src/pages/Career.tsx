import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Badge, Button, Card, DeleteButton, Empty, ErrorNote, Field, Loaded, Modal, PageHeader, SelectField, TextArea, TextField, useAction } from "../components/ui";
import { api } from "../lib/api";
import { formValues, formatDate } from "../lib/format";
import { JOB_PRIORITY, JOB_STATUS, POST_KIND, POST_STATUS, options } from "../lib/labels";
import { filterJobs, sortJobs, type JobSort } from "../lib/plan";
import type { Job, JobPriority, JobStatus, Post, PostStatus, Project } from "../lib/types";
import { PhaseSelect } from "./Plan";

// ---------- posts ----------

function PostForm({ post, onDone }: { post?: Post; onDone: () => void }) {
  const projects = useQuery({ queryKey: ["projects"], queryFn: () => api.get<Project[]>("/projects") });
  const save = useAction((values: Record<string, unknown>) => (post ? api.patch(`/posts/${post.id}`, values) : api.post("/posts", values)), onDone);
  return (
    <form
      className="space-y-3"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        save.mutate(formValues(new FormData(event.currentTarget), { numbers: ["project_id", "phase_id"] }));
      }}
    >
      <TextField label="Título" name="title" defaultValue={post?.title} required />
      <div className="grid gap-3 sm:grid-cols-3">
        <SelectField label="Tipo" name="kind" defaultValue={post?.kind ?? "short"} choices={options(POST_KIND)} />
        <SelectField label="Status" name="status" defaultValue={post?.status ?? "planned"} choices={options(POST_STATUS)} />
        <TextField label="Data planejada" name="planned_date" type="date" defaultValue={post?.planned_date ?? ""} />
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <SelectField
          label="Projeto"
          name="project_id"
          defaultValue={post?.project_id ?? ""}
          allowEmpty="Sem projeto"
          choices={(projects.data ?? []).map((project) => [String(project.id), project.name])}
        />
        <PhaseSelect value={post?.phase_id} />
      </div>
      <TextField label="Link do post publicado" name="url" type="url" defaultValue={post?.url ?? ""} placeholder="https://www.linkedin.com/posts/..." />
      <TextArea label="Texto" name="body" rows={6} defaultValue={post?.body ?? ""} />
      <ErrorNote error={save.error} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        Salvar post
      </Button>
    </form>
  );
}

const POST_COLUMNS: PostStatus[] = ["planned", "draft", "published"];

function PostCard({ post, onEdit }: { post: Post; onEdit: () => void }) {
  const change = useAction((values: Record<string, unknown>) => api.patch(`/posts/${post.id}`, values));
  const remove = useAction(() => api.delete(`/posts/${post.id}`));
  return (
    <li className="rounded-xl border border-line bg-surface p-3">
      <div className="flex items-start justify-between gap-2">
        <p className="min-w-0 font-medium wrap-anywhere">{post.title}</p>
        <Badge>{POST_KIND[post.kind]}</Badge>
      </div>
      {post.planned_date && <p className="text-xs text-muted">{formatDate(post.planned_date)}</p>}
      {post.url && (
        <a href={post.url} target="_blank" rel="noreferrer" className="text-xs text-accent-ink underline">
          Abrir post
        </a>
      )}
      <div className="mt-2 flex flex-wrap gap-1.5">
        <Button onClick={onEdit}>Editar</Button>
        <Button onClick={() => change.mutate({ archived: true })}>Arquivar</Button>
        <DeleteButton onConfirm={() => remove.mutate()} />
      </div>
      <ErrorNote error={change.error ?? remove.error} />
    </li>
  );
}

export function PostsPage() {
  const [editing, setEditing] = useState<Post | "new" | null>(null);
  const query = useQuery({ queryKey: ["posts"], queryFn: () => api.get<Post[]>("/posts") });
  return (
    <>
      <PageHeader
        title="Posts"
        description="Posts do LinkedIn planejados, em rascunho e publicados."
        action={
          <Button variant="primary" onClick={() => setEditing("new")}>
            Novo post
          </Button>
        }
      />
      <Loaded query={query}>
        {(posts) =>
          posts.length === 0 ? (
            <Empty>Planeje os posts sobre o que você está estudando e construindo.</Empty>
          ) : (
            <div className="grid gap-3 md:grid-cols-3">
              {POST_COLUMNS.map((status) => {
                const column = posts
                  .filter((post) => post.status === status)
                  .sort((a, b) => (a.planned_date ?? "9999").localeCompare(b.planned_date ?? "9999"));
                return (
                  <Card key={status} title={`${POST_STATUS[status]} (${column.length})`}>
                    {column.length === 0 ? (
                      <p className="text-sm text-faint">Nenhum.</p>
                    ) : (
                      <ul className="space-y-2">
                        {column.map((post) => (
                          <PostCard key={post.id} post={post} onEdit={() => setEditing(post)} />
                        ))}
                      </ul>
                    )}
                  </Card>
                );
              })}
            </div>
          )
        }
      </Loaded>
      {editing && (
        <Modal title={editing === "new" ? "Novo post" : "Editar post"} onClose={() => setEditing(null)}>
          <PostForm post={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />
        </Modal>
      )}
    </>
  );
}

// ---------- vagas ----------

function JobForm({ job, onDone }: { job?: Job; onDone: () => void }) {
  const save = useAction((values: Record<string, unknown>) => (job ? api.patch(`/jobs/${job.id}`, values) : api.post("/jobs", values)), onDone);
  return (
    <form
      className="space-y-3"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        save.mutate(formValues(new FormData(event.currentTarget), { numbers: ["min_semester"] }));
      }}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <TextField label="Empresa" name="company" defaultValue={job?.company} required />
        <TextField label="Vaga" name="role" defaultValue={job?.role} required />
        <SelectField label="Prioridade" name="priority" defaultValue={job?.priority ?? "also"} choices={options(JOB_PRIORITY)} />
        <TextField label="A partir do semestre" name="min_semester" type="number" min={1} max={12} defaultValue={job?.min_semester ?? ""} />
        <SelectField label="Status" name="status" defaultValue={job?.status ?? "not_applied"} choices={options(JOB_STATUS)} />
        <TextField label="Data do status" name="status_date" type="date" defaultValue={job?.status_date ?? ""} />
      </div>
      <TextField label="Link da vaga" name="url" type="url" defaultValue={job?.url ?? ""} />
      <TextArea label="Notas" name="notes" defaultValue={job?.notes ?? ""} />
      <ErrorNote error={save.error} />
      <Button type="submit" variant="primary" disabled={save.isPending}>
        Salvar vaga
      </Button>
    </form>
  );
}

function JobRow({ job, onEdit }: { job: Job; onEdit: () => void }) {
  const change = useAction((values: Record<string, unknown>) => api.patch(`/jobs/${job.id}`, values));
  const remove = useAction(() => api.delete(`/jobs/${job.id}`));
  return (
    <tr className="align-top">
      <td className="py-2 pr-3">
        <p className="font-medium">{job.company}</p>
        <p className="text-muted">
          {job.url ? (
            <a href={job.url} target="_blank" rel="noreferrer" className="underline">
              {job.role}
            </a>
          ) : (
            job.role
          )}
        </p>
      </td>
      <td className="py-2 pr-3">
        <Badge tone={job.priority === "first" ? "accent" : "neutral"}>{JOB_PRIORITY[job.priority]}</Badge>
      </td>
      <td className="num py-2 pr-3 text-muted">{job.min_semester ? `${job.min_semester}º` : "—"}</td>
      <td className="py-2 pr-3">
        {JOB_STATUS[job.status]}
        {job.status_date && <span className="block text-xs text-faint">{formatDate(job.status_date)}</span>}
      </td>
      <td className="py-2">
        <span className="flex flex-wrap gap-1.5">
          <Button onClick={onEdit}>Editar</Button>
          <Button onClick={() => change.mutate({ archived: true })}>Arquivar</Button>
          <DeleteButton onConfirm={() => remove.mutate()} />
        </span>
        <ErrorNote error={change.error ?? remove.error} />
      </td>
    </tr>
  );
}

export function JobsPage() {
  const [editing, setEditing] = useState<Job | "new" | null>(null);
  const [status, setStatus] = useState<JobStatus | "">("");
  const [priority, setPriority] = useState<JobPriority | "">("");
  const [text, setText] = useState("");
  const [sort, setSort] = useState<JobSort>("priority");
  const query = useQuery({ queryKey: ["jobs"], queryFn: () => api.get<Job[]>("/jobs") });
  return (
    <>
      <PageHeader
        title="Vagas"
        description="Estágios e vagas que você quer tentar, com prioridade e o andamento de cada candidatura."
        action={
          <Button variant="primary" onClick={() => setEditing("new")}>
            Nova vaga
          </Button>
        }
      />
      <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Buscar">
          <input className="control" value={text} onChange={(event) => setText(event.target.value)} placeholder="Empresa ou vaga" />
        </Field>
        <SelectField label="Status" value={status} onChange={(event) => setStatus(event.target.value as JobStatus | "")} allowEmpty="Todos" choices={options(JOB_STATUS)} />
        <SelectField label="Prioridade" value={priority} onChange={(event) => setPriority(event.target.value as JobPriority | "")} allowEmpty="Todas" choices={options(JOB_PRIORITY)} />
        <SelectField
          label="Ordenar por"
          value={sort}
          onChange={(event) => setSort(event.target.value as JobSort)}
          choices={[
            ["priority", "Prioridade"],
            ["company", "Empresa"],
            ["status_date", "Data do status"],
          ]}
        />
      </div>
      <Loaded query={query}>
        {(jobs) => {
          const visible = sortJobs(filterJobs(jobs, { status, priority, text }), sort);
          if (jobs.length === 0) return <Empty>Anote as vagas que você quer tentar e a partir de qual semestre elas aceitam.</Empty>;
          if (visible.length === 0) return <p className="text-muted">Nenhuma vaga com esses filtros.</p>;
          return (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-[14px]">
                <thead>
                  <tr className="tag text-faint">
                    <th className="py-1.5 font-normal">Empresa e vaga</th>
                    <th className="py-1.5 font-normal">Prioridade</th>
                    <th className="py-1.5 font-normal">Semestre</th>
                    <th className="py-1.5 font-normal">Status</th>
                    <th className="py-1.5 font-normal" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-line border-t border-line">
                  {visible.map((job) => (
                    <JobRow key={job.id} job={job} onEdit={() => setEditing(job)} />
                  ))}
                </tbody>
              </table>
            </div>
          );
        }}
      </Loaded>
      {editing && (
        <Modal title={editing === "new" ? "Nova vaga" : "Editar vaga"} onClose={() => setEditing(null)}>
          <JobForm job={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />
        </Modal>
      )}
    </>
  );
}
