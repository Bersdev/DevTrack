import Markdown, { type Components } from "react-markdown";
import { Link } from "react-router";
import remarkGfm from "remark-gfm";
import { taskAtLine } from "../lib/notes";

const NEW_PAGE = "/caderno/nova?titulo=";

/**
 * Desenha Markdown (títulos, listas, tabelas, código e tarefas) sem executar HTML:
 * o react-markdown ignora tags HTML escritas no texto, então uma anotação não roda scripts.
 */
export function MarkdownView({
  source,
  onToggleTask,
  onCreatePage,
}: {
  source: string;
  /** Recebe a linha (contando de 1) da tarefa clicada. */
  onToggleTask?: (line: number) => void;
  /** Recebe o título de um [[link]] para uma página que ainda não existe. */
  onCreatePage?: (title: string) => void;
}) {
  const components: Components = {
    a({ href = "", children }) {
      if (href.startsWith(NEW_PAGE)) {
        const title = decodeURIComponent(href.slice(NEW_PAGE.length));
        return (
          <button type="button" className="text-faint underline decoration-dashed" title="Página ainda não existe: clique para criar" onClick={() => onCreatePage?.(title)}>
            {children}
          </button>
        );
      }
      if (href.startsWith("/")) return <Link to={href}>{children}</Link>;
      return (
        <a href={href} target="_blank" rel="noreferrer noopener">
          {children}
        </a>
      );
    },
    // A caixa de cada tarefa é desenhada pelo item da lista, que sabe a linha do texto.
    // Contar caixas durante o desenho falharia: o React pode desenhar um componente duas vezes.
    li({ node, className, children }) {
      const line = node?.position?.start.line;
      const checked = className?.includes("task-list-item") && line ? taskAtLine(source, line) : null;
      if (checked === null || !line) return <li className={className}>{children}</li>;
      return (
        <li className={`${className} task-live`}>
          <input
            type="checkbox"
            checked={checked}
            disabled={!onToggleTask}
            aria-label={checked ? "Desmarcar tarefa" : "Marcar tarefa"}
            onChange={() => onToggleTask?.(line)}
          />
          {children}
        </li>
      );
    },
    input({ type, checked }) {
      // A caixa original do remark-gfm sai; o `li` acima desenha a clicável.
      // Se a linha não for reconhecida (tarefa dentro de citação, por exemplo), mostra a caixa só para leitura.
      return type === "checkbox" ? <input type="checkbox" checked={Boolean(checked)} disabled readOnly className="task-fallback" /> : null;
    },
  };
  return (
    <div className="markdown">
      <Markdown remarkPlugins={[remarkGfm]} components={components}>
        {source}
      </Markdown>
    </div>
  );
}
