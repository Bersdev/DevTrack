import { describe, expect, it } from "vitest";
import { parsePackage } from "./notionImport";

const ZEROS = { notes: 0, courses: 0, weeks: 0, checklist: 0, phases: 0, pipeline: 0, hour_targets: 0, posts: 0, jobs: 0, goals: 0, projects: 0 };
const VAZIO = { notes: [], courses: [], checklists: [], phases: [], pipeline: [], hour_targets: [], posts: [], jobs: [], goals: [], projects: [] };
const FORMATO = "O JSON não tem o formato do pacote do Notion (notes, courses, checklists, phases...).";

describe("pacote do Notion", () => {
  it("lê o JSON e conta o que há dentro", () => {
    const text = JSON.stringify({
      notes: [{ key: "a", title: "Caderno" }, { key: "b", title: "Week 0", parent_key: "a" }],
      courses: [{ title: "CS50x", weeks: [{ key: "w0", label: "Week 0" }] }],
      checklists: [],
      phases: [{ key: "f", number: "A", name: "CS50" }],
      posts: [{ key: "p1", title: "Post", kind: "short" }, { key: "p2", title: "Outro", kind: "short" }],
      goals: [{ title: "Meta", target_value: 1 }],
    });
    const result = parsePackage(text);
    expect(result.error).toBeNull();
    expect(result.counts).toEqual({ ...ZEROS, notes: 2, courses: 1, weeks: 1, phases: 1, posts: 2, goals: 1 });
  });

  it("listas ausentes valem como vazias", () => {
    expect(parsePackage('{"notes": []}').counts).toEqual(ZEROS);
  });

  it("explica quando o arquivo não é JSON", () => {
    expect(parsePackage("isto não é json").error).toBe("O arquivo não é um JSON válido.");
  });

  it("recusa JSON que não tem o formato do pacote", () => {
    expect(parsePackage("[1, 2]").error).toBe(FORMATO);
    expect(parsePackage('{"notes": "x"}').error).toBe(FORMATO);
    expect(parsePackage('{"jobs": {}}').error).toBe(FORMATO);
  });

  it("ignora um dry_run que venha no arquivo: quem decide é o botão", () => {
    expect(parsePackage('{"notes": [], "dry_run": false}').pkg).toEqual(VAZIO);
  });
});
