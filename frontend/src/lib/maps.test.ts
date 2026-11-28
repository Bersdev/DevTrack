import { describe, expect, it } from "vitest";
import { bounds, edgePath, nodeFill, wrapLabel, type MapEdge, type MapNode } from "./maps";

const node = (id: string, type: MapNode["type"], x: number, y: number, width = 200, height = 50): MapNode => ({
  id, type, x, y, width, height, label: id, fontSize: 17, bg: null, border: null, color: null, href: null, links: [], dashed: false, stroke: null,
});
const edge = (source: string, target: string, dashed = false): MapEdge => ({ id: `${source}-${target}`, source, target, dashed, color: "#2b78e4", width: 3.5 });

describe("limites do mapa", () => {
  it("engloba todos os nós com margem", () => {
    const area = bounds([node("a", "topic", 0, 0), node("b", "subtopic", 300, 400)], 20);
    expect(area).toEqual({ x: -20, y: -20, width: 540, height: 490 });
  });
  it("mapa vazio tem tamanho mínimo", () => {
    expect(bounds([], 10).width).toBeGreaterThan(0);
  });
});

describe("ligações", () => {
  const nodes = [node("a", "topic", 0, 0), node("b", "topic", 0, 150), node("l", "subtopic", -400, 0), node("r", "subtopic", 300, 0)];
  const map = new Map(nodes.map((n) => [n.id, n]));

  it("tópico abaixo: linha reta do meio da base ao meio do topo", () => {
    expect(edgePath(edge("a", "b"), map)).toBe("M 100 50 C 100 100, 100 100, 100 150");
  });
  it("subtópico à direita sai do lado direito e chega no lado esquerdo", () => {
    expect(edgePath(edge("a", "r"), map)).toBe("M 200 25 C 250 25, 250 25, 300 25");
  });
  it("subtópico à esquerda sai do lado esquerdo e chega no lado direito", () => {
    expect(edgePath(edge("a", "l"), map)).toBe("M 0 25 C -100 25, -100 25, -200 25");
  });
  it("ligação com nó inexistente não desenha nada", () => {
    expect(edgePath(edge("a", "zzz"), map)).toBeNull();
  });
});

describe("texto dentro do nó", () => {
  it("cabe numa linha quando é curto", () => {
    expect(wrapLabel("Variáveis", 240, 17)).toEqual(["Variáveis"]);
  });
  it("quebra por palavras quando é longo", () => {
    const linhas = wrapLabel("Estruturas de dados e algoritmos avançados em Python", 160, 17);
    expect(linhas.length).toBeGreaterThan(1);
    expect(linhas.join(" ")).toBe("Estruturas de dados e algoritmos avançados em Python");
  });
  it("palavra gigante não trava", () => {
    expect(wrapLabel("a".repeat(80), 100, 17).length).toBeGreaterThanOrEqual(1);
  });
});

describe("cores", () => {
  it("padrão do roadmap.sh: tópico amarelo, subtópico bege; cor do arquivo vale mais", () => {
    expect(nodeFill(node("a", "topic", 0, 0), "pending")).toBe("#ffff00");
    expect(nodeFill(node("a", "subtopic", 0, 0), "pending")).toBe("#ffe599");
    expect({ ...node("a", "topic", 0, 0), bg: "#123456" }).toBeTruthy();
    expect(nodeFill({ ...node("a", "topic", 0, 0), bg: "#123456" }, "pending")).toBe("#123456");
  });
  it("concluído e pulado ficam cinza", () => {
    expect(nodeFill(node("a", "topic", 0, 0), "done")).toBe("#d4d4d4");
    expect(nodeFill(node("a", "subtopic", 0, 0), "skipped")).toBe("#f1f1f1");
  });
});
