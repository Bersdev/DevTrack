import { describe, expect, it } from "vitest";
import { ancestors, buildTree, descendantIds, linkWikiTitles, swapOrder, taskAtLine, toggleTaskLine, weekMarks } from "./notes";

const nota = (id: number, title: string, parent_id: number | null, position = 0) => ({ id, title, parent_id, position });

describe("árvore do caderno", () => {
  it("aninha as subpáginas e ordena pela posição", () => {
    const tree = buildTree([nota(3, "Week 1", 1, 2), nota(1, "Caderno CS50", null), nota(2, "Week 0", 1, 1), nota(4, "Solta", null, 1)]);
    expect(tree.map((node) => node.note.title)).toEqual(["Caderno CS50", "Solta"]);
    expect(tree[0].children.map((node) => node.note.title)).toEqual(["Week 0", "Week 1"]);
  });

  it("página cuja mãe não veio na lista aparece na raiz", () => {
    const tree = buildTree([nota(5, "Órfã", 99)]);
    expect(tree.map((node) => node.note.title)).toEqual(["Órfã"]);
  });

  it("monta o caminho até a raiz para o breadcrumb", () => {
    const notes = [nota(1, "Caderno", null), nota(2, "Week 1", 1), nota(3, "Ponteiros", 2)];
    expect(ancestors(3, notes).map((note) => note.title)).toEqual(["Caderno", "Week 1"]);
    expect(ancestors(1, notes)).toEqual([]);
  });

  it("lista as descendentes para não mover uma página para dentro dela mesma", () => {
    const notes = [nota(1, "A", null), nota(2, "B", 1), nota(3, "C", 2), nota(4, "D", null)];
    expect([...descendantIds(1, notes)].sort()).toEqual([2, 3]);
  });
});

describe("tarefas no Markdown", () => {
  const body = ["# Dúvidas", "", "- [ ] ponteiros", "- [x] tipos", "  * [ ] subtarefa"].join("\n");

  it("diz se a linha é uma tarefa e se está marcada", () => {
    expect(taskAtLine(body, 3)).toBe(false);
    expect(taskAtLine(body, 4)).toBe(true);
    expect(taskAtLine(body, 5)).toBe(false);
    expect(taskAtLine(body, 1)).toBeNull();
    expect(taskAtLine(body, 99)).toBeNull();
  });

  it("marca e desmarca a tarefa da linha indicada (contando de 1)", () => {
    expect(toggleTaskLine(body, 3).split("\n")[2]).toBe("- [x] ponteiros");
    expect(toggleTaskLine(body, 4).split("\n")[3]).toBe("- [ ] tipos");
    expect(toggleTaskLine(body, 4).split("\n")[2]).toBe("- [ ] ponteiros");
    expect(toggleTaskLine(body, 5)).toContain("  * [x] subtarefa");
  });

  it("linha que não é tarefa não muda nada", () => {
    expect(toggleTaskLine(body, 1)).toBe(body);
    expect(toggleTaskLine(body, 42)).toBe(body);
  });
});

describe("links entre páginas", () => {
  const notes = [nota(7, "Glossário", null), nota(8, "Week 1", null)];

  it("transforma [[Título]] num link para a página, sem diferenciar acentos e maiúsculas", () => {
    expect(linkWikiTitles("Veja [[glossario]] e [[Week 1]].", notes)).toBe("Veja [glossario](/caderno/7) e [Week 1](/caderno/8).");
  });

  it("página que não existe vira link para criá-la", () => {
    expect(linkWikiTitles("[[Ponteiros]]", notes)).toBe("[Ponteiros](/caderno/nova?titulo=Ponteiros)");
  });

  it("não mexe em código", () => {
    expect(linkWikiTitles("`[[Glossário]]`", notes)).toBe("`[[Glossário]]`");
  });
});

describe("marcas da semana do curso", () => {
  it("conta quantas das três marcas estão feitas", () => {
    expect(weekMarks({ lecture_done: true, pset_done: false, reviewed: false })).toBe(1);
    expect(weekMarks({ lecture_done: true, pset_done: true, reviewed: true })).toBe(3);
  });
});

describe("reordenar", () => {
  const items = [{ id: 1, position: 0 }, { id: 2, position: 1 }, { id: 3, position: 5 }];

  it("troca a posição com o vizinho", () => {
    expect(swapOrder(items, 2, -1)).toEqual([{ id: 3, position: 1 }, { id: 2, position: 5 }]);
    expect(swapOrder(items, 0, 1)).toEqual([{ id: 1, position: 1 }, { id: 2, position: 0 }]);
  });

  it("posições iguais ganham valores diferentes", () => {
    expect(swapOrder([{ id: 1, position: 4 }, { id: 2, position: 4 }], 1, -1)).toEqual([{ id: 2, position: 4 }, { id: 1, position: 5 }]);
  });

  it("fora da lista não faz nada", () => {
    expect(swapOrder(items, 0, -1)).toEqual([]);
    expect(swapOrder(items, 2, 1)).toEqual([]);
  });
});
