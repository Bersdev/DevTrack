import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { api, queryString } from "../lib/api";
import { swapOrder } from "../lib/notes";
import type { ChecklistItem } from "../lib/types";
import { Button, Card, ErrorNote, Loaded, useAction } from "./ui";

/**
 * Lista de verificação de um escopo: "week:AAAA-MM-DD" (a semana que começa nessa segunda)
 * ou "note:<id>" (uma página do Caderno). Marcar, desmarcar, renomear, reordenar e excluir.
 */
export function Checklist({ scope, title }: { scope: string; title: string }) {
  const query = useQuery({ queryKey: ["checklist", scope], queryFn: () => api.get<ChecklistItem[]>(`/checklist${queryString({ scope })}`) });
  const [text, setText] = useState("");
  const add = useAction((value: string) => api.post("/checklist", { scope, text: value }), () => setText(""));
  const update = useAction(({ id, ...changes }: { id: number } & Partial<ChecklistItem>) => api.patch(`/checklist/${id}`, changes));
  const remove = useAction((id: number) => api.delete(`/checklist/${id}`));
  const move = useAction((changes: { id: number; position: number }[]) => Promise.all(changes.map(({ id, position }) => api.patch(`/checklist/${id}`, { position }))));

  return (
    <Card
      title={title}
      action={
        query.data && query.data.length > 0 ? (
          <span className="num text-[13px] text-muted">
            {query.data.filter((item) => item.done).length}/{query.data.length}
          </span>
        ) : undefined
      }
    >
      <ErrorNote error={add.error ?? update.error ?? remove.error ?? move.error} />
      <Loaded query={query}>
        {(items) => (
          <ul className="space-y-1">
            {items.length === 0 && <li className="text-[14px] text-muted">Nada na lista ainda.</li>}
            {items.map((item, index) => (
              <li key={item.id} className="group flex items-center gap-2">
                <input
                  type="checkbox"
                  className="size-4 shrink-0 cursor-pointer accent-[var(--accent)]"
                  checked={item.done}
                  aria-label={item.done ? `Desmarcar ${item.text}` : `Marcar ${item.text}`}
                  onChange={() => update.mutate({ id: item.id, done: !item.done })}
                />
                <input
                  className={`min-w-0 flex-1 rounded-md bg-transparent px-1.5 py-1 hover:bg-raised focus-visible:bg-raised ${item.done ? "text-muted line-through" : ""}`}
                  defaultValue={item.text}
                  aria-label="Texto do item"
                  maxLength={500}
                  onBlur={(event) => {
                    const value = event.target.value.trim();
                    if (value && value !== item.text) update.mutate({ id: item.id, text: value });
                    else event.target.value = item.text;
                  }}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") event.currentTarget.blur();
                  }}
                />
                <span className="flex shrink-0 gap-0.5 opacity-60 group-hover:opacity-100">
                  <IconButton label="Subir" disabled={index === 0} onClick={() => move.mutate(swapOrder(items, index, -1))}>
                    <ArrowUp size={14} />
                  </IconButton>
                  <IconButton label="Descer" disabled={index === items.length - 1} onClick={() => move.mutate(swapOrder(items, index, 1))}>
                    <ArrowDown size={14} />
                  </IconButton>
                  <IconButton label="Excluir item" onClick={() => remove.mutate(item.id)}>
                    <Trash2 size={14} />
                  </IconButton>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Loaded>
      <form
        className="mt-3 flex gap-2"
        onSubmit={(event: FormEvent) => {
          event.preventDefault();
          if (text.trim()) add.mutate(text.trim());
        }}
      >
        <input className="control" placeholder="Novo item" value={text} maxLength={500} onChange={(event) => setText(event.target.value)} aria-label="Novo item" />
        <Button type="submit" disabled={add.isPending || !text.trim()}>
          Adicionar
        </Button>
      </form>
    </Card>
  );
}

export function IconButton({ label, onClick, disabled, children }: { label: string; onClick: () => void; disabled?: boolean; children: React.ReactNode }) {
  return (
    <button type="button" aria-label={label} title={label} disabled={disabled} onClick={onClick} className="rounded-md p-1.5 text-muted hover:bg-raised hover:text-ink disabled:opacity-30">
      {children}
    </button>
  );
}
