import { useMutation, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useEffect, useRef, useState, type ButtonHTMLAttributes, type ReactNode } from "react";
import { ApiError } from "../lib/api";

type Variant = "primary" | "ghost" | "danger";

const VARIANTS: Record<Variant, string> = {
  primary: "btn-primary",
  ghost: "",
  danger: "btn-danger",
};

/** Botão `[ Salvar ]`. Com `keys="Alt+S"`, o atalho também aciona o botão. */
export function Button({
  variant = "ghost",
  className = "",
  keys,
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; keys?: string }) {
  const ref = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!keys) return;
    const [mod, key] = keys.split("+");
    const onKey = (event: KeyboardEvent) => {
      if (mod === "Alt" && event.altKey && event.key.toLowerCase() === key.toLowerCase() && ref.current && !ref.current.disabled) {
        event.preventDefault();
        ref.current.click();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [keys]);
  return (
    <button ref={ref} type="button" {...props} className={`btn ${VARIANTS[variant]} ${className}`} aria-keyshortcuts={keys}>
      {children}
      {keys && <kbd className="hidden sm:inline">{keys}</kbd>}
    </button>
  );
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="tag mb-1.5 block text-muted">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-faint">{hint}</span>}
    </label>
  );
}

export function TextField({
  label,
  hint,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  return (
    <Field label={label} hint={hint}>
      <input className="control" {...props} />
    </Field>
  );
}

export function TextArea({
  label,
  hint,
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label: string; hint?: string }) {
  return (
    <Field label={label} hint={hint}>
      <textarea className="control" rows={3} {...props} />
    </Field>
  );
}

export function SelectField({
  label,
  choices,
  allowEmpty,
  ...props
}: React.SelectHTMLAttributes<HTMLSelectElement> & {
  label: string;
  choices: [string, string][];
  allowEmpty?: string;
}) {
  return (
    <Field label={label}>
      <select className="control" {...props}>
        {allowEmpty !== undefined && <option value="">{allowEmpty}</option>}
        {choices.map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </Field>
  );
}

const TONES = {
  neutral: "border-line-strong text-muted",
  accent: "border-accent bg-accent text-on-accent",
  ok: "border-ok text-ok",
  danger: "border-danger text-danger",
};

/** Etiqueta serigrafada: texto pequeno em mono dentro de uma moldura fina. */
export function Badge({ tone = "neutral", children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return <span className={`tag inline-block rounded-[5px] border px-1.5 py-px leading-tight ${TONES[tone]}`}>{children}</span>;
}

/** Progresso: uma fileira de teclas, as acesas em laranja. */
export function Progress({ value, label }: { value: number; label: string }) {
  const clamped = Math.min(100, Math.max(0, value));
  return (
    <div role="progressbar" aria-label={label} aria-valuenow={clamped} aria-valuemin={0} aria-valuemax={100} className="blocks">
      <span style={{ width: `${clamped}%` }} />
    </div>
  );
}

export function PageHeader({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-4 border-b border-line-strong pb-5">
      <div className="min-w-0">
        <h1 className="font-serif break-words text-[40px] leading-none sm:text-[52px]">{title}</h1>
        {description && <p className="mt-3 max-w-[62ch] text-muted">{description}</p>}
      </div>
      {action}
    </header>
  );
}

export function SectionTitle({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
      <h2 className="font-serif text-[28px] leading-none">{children}</h2>
      {action}
    </div>
  );
}

export function Panel({ className = "", children }: { className?: string; children: ReactNode }) {
  return <div className={`card p-5 ${className}`}>{children}</div>;
}

export function Empty({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="dots rounded-2xl border border-dashed border-line-strong px-4 py-10 text-center text-muted">
      <p>{children}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}

const FIELD_LABELS: Record<string, string> = {
  title: "Título",
  name: "Nome",
  email: "E-mail",
  password: "Senha",
  new_password: "Nova senha",
  current_password: "Senha atual",
  description: "Descrição",
  entry_date: "Data",
  study_date: "Data",
  start_date: "Início",
  due_date: "Prazo",
  target_date: "Previsão de conclusão",
  duration_minutes: "Duração",
  progress_percent: "Conclusão",
  target_value: "Valor a alcançar",
  manual_value: "Valor atual",
  github_url: "Link do GitHub",
  demo_url: "Link de demonstração",
  image_url: "Endereço da imagem",
  avatar_url: "Endereço da foto",
  url: "Link",
  timezone: "Fuso horário",
};

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null;
  const fields = error instanceof ApiError ? error.errors : [];
  const message = error instanceof Error ? error.message : "Algo deu errado.";
  return (
    <div role="alert" className="rounded-xl border border-danger bg-danger/8 px-3 py-2 text-sm text-danger">
      <p>{message}</p>
      {fields.length > 0 && (
        <ul className="mt-1 list-inside list-disc">
          {fields.map((item) => (
            <li key={`${item.field}${item.message}`}>
              {item.field ? `${FIELD_LABELS[item.field] ?? item.field}: ` : ""}
              {item.message}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Carregador: três teclas que afundam em sequência. */
export function DotLoader({ label = "Carregando" }: { label?: string }) {
  return (
    <span role="status" aria-label={label} className="key-loader my-6">
      {Array.from({ length: 3 }, (_, n) => (
        <i key={n} style={{ "--n": n } as React.CSSProperties} />
      ))}
    </span>
  );
}

/** Mostra carregamento e erro de uma consulta. Só desenha o conteúdo quando os dados chegam. */
export function Loaded<T>({ query, children }: { query: UseQueryResult<T>; children: (data: T) => ReactNode }) {
  if (query.isPending) return <DotLoader />;
  if (query.isError) return <ErrorNote error={query.error} />;
  return <>{children(query.data)}</>;
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (dialog && !dialog.open) dialog.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onClose={onClose}
      className="w-[calc(100%-2rem)] max-w-2xl rounded-3xl border border-line-strong bg-surface p-0 shadow-[0_6px_0_var(--line)]"
    >
      <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
        <h2 className="font-serif text-[26px] leading-none">{title}</h2>
        <button type="button" aria-label="Fechar" onClick={() => ref.current?.close()} className="rounded-full p-1.5 text-muted hover:bg-raised hover:text-ink">
          <X size={16} />
        </button>
      </div>
      <div className="max-h-[75vh] overflow-y-auto p-5">{children}</div>
    </dialog>
  );
}

export function DeleteButton({ onConfirm, label = "Excluir" }: { onConfirm: () => void; label?: string }) {
  const [asking, setAsking] = useState(false);
  if (!asking) return <Button onClick={() => setAsking(true)}>{label}</Button>;
  return (
    <span className="inline-flex gap-1.5">
      <Button variant="danger" onClick={onConfirm}>
        Confirmar exclusão
      </Button>
      <Button onClick={() => setAsking(false)}>Manter</Button>
    </span>
  );
}

/** Executa uma alteração e atualiza todas as telas, pois os indicadores dependem de vários módulos. */
export function useAction<T = void>(action: (values: T) => Promise<unknown>, onDone?: () => void) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: action,
    onSuccess: async () => {
      await client.invalidateQueries();
      onDone?.();
    },
  });
}

/** Placa do painel: legenda serigrafada em cima (ícone opcional) e ação à direita. */
export function Card({
  title,
  icon,
  action,
  className = "",
  children,
}: {
  title: string;
  icon?: ReactNode;
  action?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  return (
    <section className={`card p-5 ${className}`} aria-label={title}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-x-3 gap-y-2 border-b border-line pb-3">
        <h2 className="tag flex items-center gap-2 text-ink">
          {icon && (
            <span className="text-accent-ink" aria-hidden="true">
              {icon}
            </span>
          )}
          {title}
        </h2>
        {action}
      </div>
      {children}
    </section>
  );
}
