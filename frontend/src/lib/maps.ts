/** Geometria do mapa no estilo roadmap.sh: limites, ligações curvas, quebra de texto e cores. */

export type NodeStatus = "pending" | "learning" | "done" | "skipped";

export interface MapNode {
  id: string;
  type: "title" | "topic" | "subtopic" | "section" | "paragraph" | "label" | "button" | "linksgroup" | "vertical" | "horizontal";
  x: number;
  y: number;
  width: number;
  height: number;
  label: string;
  fontSize: number;
  bg: string | null;
  border: string | null;
  color: string | null;
  href: string | null;
  links: { label: string; url: string }[];
  dashed: boolean;
  stroke: string | null;
  /** Detalhes do tópico (trilhas por fases): descrição, critério de conclusão, duração e recursos. */
  info?: {
    description: string;
    exit: string;
    duration: string;
    resources: { title: string; url: string; kind: string; cost: string }[];
  } | null;
}

export interface MapEdge {
  id: string;
  source: string;
  target: string;
  dashed: boolean;
  color: string;
  width: number;
}

export interface MapGraph {
  nodes: MapNode[];
  edges: MapEdge[];
}

export function bounds(nodes: MapNode[], padding = 40): { x: number; y: number; width: number; height: number } {
  if (nodes.length === 0) return { x: 0, y: 0, width: 400, height: 300 };
  const left = Math.min(...nodes.map((n) => n.x));
  const top = Math.min(...nodes.map((n) => n.y));
  const right = Math.max(...nodes.map((n) => n.x + n.width));
  const bottom = Math.max(...nodes.map((n) => n.y + n.height));
  return { x: left - padding, y: top - padding, width: right - left + padding * 2, height: bottom - top + padding * 2 };
}

/** Curva do meio de um lado do nó de origem ao meio do lado voltado do nó de destino. */
export function edgePath(edge: MapEdge, nodes: Map<string, MapNode>): string | null {
  const a = nodes.get(edge.source);
  const b = nodes.get(edge.target);
  if (!a || !b) return null;
  let from: [number, number];
  let to: [number, number];
  let horizontal: boolean;
  if (b.x >= a.x + a.width) {
    from = [a.x + a.width, a.y + a.height / 2];
    to = [b.x, b.y + b.height / 2];
    horizontal = true;
  } else if (b.x + b.width <= a.x) {
    from = [a.x, a.y + a.height / 2];
    to = [b.x + b.width, b.y + b.height / 2];
    horizontal = true;
  } else if (b.y >= a.y + a.height) {
    from = [a.x + a.width / 2, a.y + a.height];
    to = [b.x + b.width / 2, b.y];
    horizontal = false;
  } else {
    from = [a.x + a.width / 2, a.y];
    to = [b.x + b.width / 2, b.y + b.height];
    horizontal = false;
  }
  const mid = horizontal ? (to[0] - from[0]) / 2 : (to[1] - from[1]) / 2;
  const c1: [number, number] = horizontal ? [from[0] + mid, from[1]] : [from[0], from[1] + mid];
  const c2: [number, number] = horizontal ? [to[0] - mid, to[1]] : [to[0], to[1] - mid];
  return `M ${from[0]} ${from[1]} C ${c1[0]} ${c1[1]}, ${c2[0]} ${c2[1]}, ${to[0]} ${to[1]}`;
}

/** Quebra o texto em linhas que cabem na largura (estimativa pela largura média de um caractere). */
export function wrapLabel(text: string, width: number, fontSize: number): string[] {
  const perLine = Math.max(4, Math.floor((width - 16) / (fontSize * 0.55)));
  const lines: string[] = [];
  let current = "";
  for (const word of text.split(/\s+/).filter(Boolean)) {
    const chunks = word.length > perLine ? word.match(new RegExp(`.{1,${perLine}}`, "g")) ?? [word] : [word];
    for (const chunk of chunks) {
      const next = current ? `${current} ${chunk}` : chunk;
      if (next.length <= perLine) current = next;
      else {
        if (current) lines.push(current);
        current = chunk;
      }
    }
  }
  if (current) lines.push(current);
  return lines.length ? lines : [""];
}

export function nodeFill(node: MapNode, status: NodeStatus): string {
  if (status === "done") return "#d4d4d4";
  if (status === "skipped") return "#f1f1f1";
  if (node.bg) return node.bg;
  if (node.type === "topic") return "#ffff00";
  if (node.type === "subtopic") return "#ffe599";
  return "#ffffff";
}

export const STATUS_LABEL: Record<NodeStatus, string> = {
  pending: "Pendente",
  learning: "Estudando",
  done: "Concluído",
  skipped: "Pular",
};
