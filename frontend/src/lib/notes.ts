/** Lógica do Caderno sem React: árvore de páginas, tarefas no Markdown e links [[Título]]. */

export interface NoteLike {
  id: number;
  title: string;
  parent_id: number | null;
  position: number;
}

export interface TreeNode<T extends NoteLike> {
  note: T;
  children: TreeNode<T>[];
}

/** Aninha as páginas pela mãe. Uma página cuja mãe não está na lista (arquivada, por exemplo) fica na raiz. */
export function buildTree<T extends NoteLike>(notes: T[]): TreeNode<T>[] {
  const nodes = new Map(notes.map((note) => [note.id, { note, children: [] as TreeNode<T>[] }]));
  const roots: TreeNode<T>[] = [];
  for (const node of nodes.values()) {
    const parent = node.note.parent_id === null ? undefined : nodes.get(node.note.parent_id);
    (parent ? parent.children : roots).push(node);
  }
  const sort = (list: TreeNode<T>[]) => {
    list.sort((a, b) => a.note.position - b.note.position || a.note.id - b.note.id);
    list.forEach((node) => sort(node.children));
  };
  sort(roots);
  return roots;
}

/** Caminho da raiz até a mãe da página, para o breadcrumb. */
export function ancestors<T extends NoteLike>(id: number, notes: T[]): T[] {
  const byId = new Map(notes.map((note) => [note.id, note]));
  const path: T[] = [];
  let current = byId.get(id);
  while (current?.parent_id != null && path.length < notes.length) {
    const parent = byId.get(current.parent_id);
    if (!parent) break;
    path.unshift(parent);
    current = parent;
  }
  return path;
}

/** Todas as páginas abaixo de uma página: não podem virar mãe dela. */
export function descendantIds(id: number, notes: NoteLike[]): Set<number> {
  const found = new Set<number>();
  const queue = [id];
  while (queue.length) {
    const current = queue.shift();
    for (const note of notes) {
      if (note.parent_id === current && !found.has(note.id)) {
        found.add(note.id);
        queue.push(note.id);
      }
    }
  }
  return found;
}

const TASK = /^(\s*[-*+]\s+\[)([ xX])(\])/;
const FENCE = /^\s*(```|~~~)/;

/**
 * A tarefa é identificada pela linha do texto (contando de 1), que o react-markdown informa
 * em cada item de lista. Devolve se está marcada, ou null quando a linha não é uma tarefa.
 */
export function taskAtLine(body: string, line: number): boolean | null {
  const match = TASK.exec(body.split("\n")[line - 1] ?? "");
  return match ? match[2] !== " " : null;
}

/** Marca ou desmarca a tarefa da linha indicada. Outra linha qualquer fica como está. */
export function toggleTaskLine(body: string, line: number): string {
  const checked = taskAtLine(body, line);
  if (checked === null) return body;
  const lines = body.split("\n");
  lines[line - 1] = lines[line - 1].replace(TASK, `$1${checked ? " " : "x"}$3`);
  return lines.join("\n");
}

function normalize(text: string): string {
  return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase().trim();
}

/** Troca [[Título]] por um link Markdown. Trechos de código (`...` e blocos ```) ficam intactos. */
export function linkWikiTitles(body: string, notes: NoteLike[]): string {
  const byTitle = new Map(notes.map((note) => [normalize(note.title), note.id]));
  const link = (text: string) =>
    text.replace(/\[\[([^[\]\n]{1,200})\]\]/g, (_, title: string) => {
      const id = byTitle.get(normalize(title));
      return id === undefined ? `[${title}](/caderno/nova?titulo=${encodeURIComponent(title)})` : `[${title}](/caderno/${id})`;
    });
  let inCode = false;
  return body
    .split("\n")
    .map((line) => {
      if (FENCE.test(line)) {
        inCode = !inCode;
        return line;
      }
      if (inCode) return line;
      // As partes ímpares do split por crase estão dentro de `código`.
      return line
        .split("`")
        .map((part, i) => (i % 2 === 0 ? link(part) : part))
        .join("`");
    })
    .join("\n");
}

export function weekMarks(week: { lecture_done: boolean; pset_done: boolean; reviewed: boolean }): number {
  return Number(week.lecture_done) + Number(week.pset_done) + Number(week.reviewed);
}

/** Para subir (-1) ou descer (+1) um item: as duas posições a gravar, trocadas com o vizinho. */
export function swapOrder(items: { id: number; position: number }[], index: number, delta: -1 | 1): { id: number; position: number }[] {
  const moving = items[index];
  const neighbor = items[index + delta];
  if (!moving || !neighbor) return [];
  if (moving.position !== neighbor.position) {
    return [
      { id: moving.id, position: neighbor.position },
      { id: neighbor.id, position: moving.position },
    ];
  }
  // Empate: quem sobe fica com o número menor.
  const base = neighbor.position;
  return delta < 0
    ? [{ id: moving.id, position: base }, { id: neighbor.id, position: base + 1 }]
    : [{ id: moving.id, position: base + 1 }, { id: neighbor.id, position: base }];
}
