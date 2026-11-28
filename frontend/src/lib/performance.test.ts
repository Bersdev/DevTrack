import { describe, expect, it } from "vitest";
import { compareLabel, dailyPoints, periodLabel } from "./performance";

describe("desempenho", () => {
  it("compara com o período anterior em palavras", () => {
    expect(compareLabel(5, 2)).toEqual({ text: "+3 em relação ao período anterior", tone: "up" });
    expect(compareLabel(2, 5)).toEqual({ text: "−3 em relação ao período anterior", tone: "down" });
    expect(compareLabel(4, 4)).toEqual({ text: "Igual ao período anterior", tone: "same" });
    expect(compareLabel(3, 0)).toEqual({ text: "+3 em relação ao período anterior", tone: "up" });
    expect(compareLabel(0, 0)).toBeNull();
  });

  it("nomeia os períodos", () => {
    expect(periodLabel(7)).toBe("7 dias");
    expect(periodLabel(365)).toBe("1 ano");
  });

  it("em períodos longos agrupa os dias em semanas para o gráfico ficar legível", () => {
    const dias = Array.from({ length: 90 }, (_, i) => ({ date: `2026-09-${String((i % 28) + 1).padStart(2, "0")}`, videos: 1, minutes: 10 }));
    expect(dailyPoints(dias.slice(0, 30), 30)).toHaveLength(30);
    const semanas = dailyPoints(dias, 90);
    expect(semanas.length).toBeLessThanOrEqual(14);
    expect(semanas.reduce((soma, p) => soma + p.minutes, 0)).toBe(900);
  });
});
