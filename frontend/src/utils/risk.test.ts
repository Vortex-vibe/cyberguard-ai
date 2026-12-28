import { describe, expect, it } from "vitest";
import { labelBadgeClass, normalizeRisk, riskBadgeClass } from "./risk";

describe("risk utils", () => {
  it("normalizes level strings", () => {
    expect(normalizeRisk("CRITICAL")).toBe("critical");
    expect(normalizeRisk("High")).toBe("high");
    expect(normalizeRisk("medium")).toBe("medium");
    expect(normalizeRisk("low")).toBe("low");
    expect(normalizeRisk("weird")).toBe("unknown");
  });

  it("falls back to score bands", () => {
    expect(normalizeRisk(undefined, 95)).toBe("critical");
    expect(normalizeRisk(undefined, 60)).toBe("high");
    expect(normalizeRisk(undefined, 35)).toBe("medium");
    expect(normalizeRisk(undefined, 10)).toBe("low");
  });

  it("returns distinct badge classes per level and label", () => {
    expect(riskBadgeClass("critical")).toContain("red");
    expect(riskBadgeClass("low")).toContain("emerald");
    expect(labelBadgeClass("BOT")).toContain("red");
    expect(labelBadgeClass("BENIGN")).toContain("emerald");
  });
});
