import { useMemo } from "react";
import { bounds, edgePath, nodeFill, wrapLabel, type MapGraph, type MapNode, type NodeStatus } from "../lib/maps";

const FONT = "'Balsamiq Sans', 'Comic Neue', 'Segoe Print', 'Inter Variable', system-ui, sans-serif";

function Label({ node, lines, color, strike }: { node: MapNode; lines: string[]; color: string; strike?: boolean }) {
  const lineHeight = node.fontSize * 1.25;
  const startY = node.y + node.height / 2 - ((lines.length - 1) * lineHeight) / 2;
  return (
    <text x={node.x + node.width / 2} y={startY} textAnchor="middle" dominantBaseline="central" fontSize={node.fontSize} fontFamily={FONT} fill={color} textDecoration={strike ? "line-through" : undefined} style={{ pointerEvents: "none", userSelect: "none" }}>
      {lines.map((line, index) => (
        <tspan key={index} x={node.x + node.width / 2} dy={index === 0 ? 0 : lineHeight}>
          {line}
        </tspan>
      ))}
    </text>
  );
}

function StudyNode({ node, status, selected, onSelect }: { node: MapNode; status: NodeStatus; selected: boolean; onSelect: (id: string) => void }) {
  const lines = wrapLabel(node.label, node.width, node.fontSize);
  const border = status === "learning" ? "#2b78e4" : node.border ?? "#000000";
  return (
    <g
      role="button"
      tabIndex={0}
      aria-label={`${node.label}: ${status}`}
      aria-pressed={selected}
      onClick={() => onSelect(node.id)}
      onKeyDown={(event) => (event.key === "Enter" || event.key === " ") && (event.preventDefault(), onSelect(node.id))}
      style={{ cursor: "pointer", outline: "none" }}
      opacity={status === "skipped" ? 0.7 : 1}
    >
      {selected && <rect x={node.x - 6} y={node.y - 6} width={node.width + 12} height={node.height + 12} rx={10} fill="none" stroke="#2b78e4" strokeWidth={3} strokeDasharray="6 4" />}
      <rect x={node.x} y={node.y} width={node.width} height={node.height} rx={6} fill={nodeFill(node, status)} stroke={border} strokeWidth={status === "learning" ? 4 : 2} strokeDasharray={status === "skipped" ? "6 4" : undefined} />
      <Label node={node} lines={lines} color={node.color ?? "#000000"} strike={status === "done" || status === "skipped"} />
    </g>
  );
}

function Decor({ node, selected, onSelect }: { node: MapNode; selected: boolean; onSelect: (id: string) => void }) {
  if (node.type === "vertical" || node.type === "horizontal") {
    const x = node.x + (node.type === "vertical" ? node.width / 2 : 0);
    const y = node.y + (node.type === "horizontal" ? node.height / 2 : 0);
    return (
      <line x1={x} y1={y} x2={node.type === "vertical" ? x : node.x + node.width} y2={node.type === "vertical" ? node.y + node.height : y} stroke={node.stroke ?? "#2b78e4"} strokeWidth={3.5} strokeLinecap="round" strokeDasharray={node.dashed ? "0.8 8" : undefined} />
    );
  }
  const lines = wrapLabel(node.label, node.width, node.fontSize);
  if (node.type === "title" || node.type === "label") {
    return <Label node={node} lines={lines} color={node.type === "title" ? "#000000" : node.color ?? "#000000"} />;
  }
  // Blocos de links e botões não mostram o endereço: o link só aparece no painel, ao clicar.
  const hasLinks = node.type === "linksgroup" || node.type === "button" || Boolean(node.href);
  const count = node.type === "linksgroup" ? node.links.length : node.href ? 1 : 0;
  const body = (
    <g>
      {selected && <rect x={node.x - 6} y={node.y - 6} width={node.width + 12} height={(node.type === "linksgroup" ? Math.min(node.height, 70) : node.height) + 12} rx={12} fill="none" stroke="#2b78e4" strokeWidth={3} strokeDasharray="6 4" />}
      <rect x={node.x} y={node.y} width={node.width} height={node.type === "linksgroup" ? Math.min(node.height, 70) : node.height} rx={node.type === "button" ? 8 : 8} fill={node.bg ?? "#ffffff"} stroke={node.border ?? "#000000"} strokeWidth={node.type === "button" ? 0 : 2} />
      {node.type === "linksgroup" ? (
        <>
          <text x={node.x + 16} y={node.y + 28} fontSize={node.fontSize} fontFamily={FONT} fontWeight={700} fill="#000000" style={{ pointerEvents: "none" }}>
            {node.label.slice(0, 26)}
          </text>
          <text x={node.x + 16} y={node.y + 52} fontSize={node.fontSize - 3} fontFamily={FONT} fill="#1d4ed8" style={{ pointerEvents: "none" }}>
            {count} {count === 1 ? "link" : "links"} · clique para ver
          </text>
        </>
      ) : (
        <Label node={node} lines={lines} color={node.color ?? "#000000"} />
      )}
    </g>
  );
  if (!hasLinks) return body;
  return (
    <g role="button" tabIndex={0} aria-label={`${node.label}: ver links`} onClick={() => onSelect(node.id)} onKeyDown={(event) => (event.key === "Enter" || event.key === " ") && (event.preventDefault(), onSelect(node.id))} style={{ cursor: "pointer", outline: "none" }}>
      {body}
    </g>
  );
}

/** Mapa desenhado como no roadmap.sh: tópicos amarelos, subtópicos bege, ligações azuis, sobre um fundo claro. */
export function RoadmapCanvas({
  graph,
  states,
  selectedId,
  onSelect,
  zoom,
}: {
  graph: MapGraph;
  states: Record<string, NodeStatus>;
  selectedId: string | null;
  onSelect: (id: string) => void;
  zoom: number;
}) {
  const area = useMemo(() => bounds(graph.nodes), [graph.nodes]);
  const byId = useMemo(() => new Map(graph.nodes.map((node) => [node.id, node])), [graph.nodes]);
  const study = graph.nodes.filter((node) => node.type === "topic" || node.type === "subtopic");
  const decor = graph.nodes.filter((node) => node.type !== "topic" && node.type !== "subtopic");
  return (
    <svg
      role="group"
      aria-label="Mapa do roadmap"
      viewBox={`${area.x} ${area.y} ${area.width} ${area.height}`}
      width={area.width * zoom}
      height={area.height * zoom}
      className="block max-w-none"
    >
      {graph.edges.map((edge) => {
        const d = edgePath(edge, byId);
        return d ? <path key={edge.id} d={d} fill="none" stroke={edge.color} strokeWidth={edge.width} strokeLinecap="round" strokeDasharray={edge.dashed ? "0.8 8" : undefined} /> : null;
      })}
      {decor.map((node) => (
        <Decor key={node.id} node={node} selected={selectedId === node.id} onSelect={onSelect} />
      ))}
      {study.map((node) => (
        <StudyNode key={node.id} node={node} status={states[node.id] ?? "pending"} selected={selectedId === node.id} onSelect={onSelect} />
      ))}
    </svg>
  );
}
