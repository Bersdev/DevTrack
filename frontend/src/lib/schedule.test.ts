import { describe, expect, it } from "vitest";
import { addDays, mondayOf, shiftWeek, weekdayLabel, weekRangeLabel } from "./schedule";

describe("datas do cronograma", () => {
  it("a semana começa na segunda-feira", () => {
    expect(mondayOf("2026-11-23")).toBe("2026-11-23");
    expect(mondayOf("2026-11-26")).toBe("2026-11-23");
    expect(mondayOf("2026-11-29")).toBe("2026-11-23");
    expect(mondayOf("2026-12-01")).toBe("2026-11-30");
  });

  it("soma dias atravessando mês e ano", () => {
    expect(addDays("2026-11-30", 1)).toBe("2026-12-01");
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(addDays("2026-03-01", -1)).toBe("2026-02-28");
  });

  it("anda de semana em semana", () => {
    expect(shiftWeek("2026-11-23", 1)).toBe("2026-11-30");
    expect(shiftWeek("2026-11-23", -1)).toBe("2026-11-16");
  });

  it("rótulos em português", () => {
    expect(weekdayLabel("2026-11-23")).toBe("Segunda");
    expect(weekdayLabel("2026-11-29")).toBe("Domingo");
    expect(weekRangeLabel("2026-11-23", "2026-11-29")).toBe("23 nov – 29 nov");
    expect(weekRangeLabel("2026-12-28", "2027-01-03")).toBe("28 dez 2026 – 3 jan 2027");
  });
});
