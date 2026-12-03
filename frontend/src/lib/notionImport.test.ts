import { describe, expect, it } from "vitest";
import { parsePackage } from "./notionImport";

describe("pacote do Notion", () => {
  it("lê o JSON e conta o que há dentro", () => {
    const text = JSON.stringify({
      notes: [{ key: "a", title: "Caderno" }, { key: "b", title: "Week 0", parent_key: "a" }],
      courses: [{ title: "CS50x", weeks: [{ key: "w0", label: "Week 0" }] }],
      checklists: [],
    });
    const result = parsePackage(text);
    expect(result.error).toBeNull();
    expect(result.counts).toEqual({ notes: 2, courses: 1, weeks: 1, checklist: 0 });
  });

  it("listas ausentes valem como vazias", () => {
    expect(parsePackage('{"notes": []}').counts).toEqual({ notes: 0, courses: 0, weeks: 0, checklist: 0 });
  });

  it("explica quando o arquivo não é JSON", () => {
    expect(parsePackage("isto não é json").error).toBe("O arquivo não é um JSON válido.");
  });

  it("recusa JSON que não tem o formato do pacote", () => {
    expect(parsePackage("[1, 2]").error).toBe("O JSON não tem o formato do pacote do Notion (notes, courses, checklists).");
    expect(parsePackage('{"notes": "x"}').error).toBe("O JSON não tem o formato do pacote do Notion (notes, courses, checklists).");
  });

  it("ignora um dry_run que venha no arquivo: quem decide é o botão", () => {
    expect(parsePackage('{"notes": [], "dry_run": false}').pkg).toEqual({ notes: [], courses: [], checklists: [] });
  });
});
