import { describe, expect, it } from "vitest";
import { cn, formatNumber, formatPercent, titleCase, truncate } from "./format";

describe("format utils", () => {
  it("formats numbers with separators and handles nulls", () => {
    expect(formatNumber(1234567)).toBe("1,234,567");
    expect(formatNumber(null)).toBe("—");
    expect(formatNumber("not-a-number")).toBe("—");
  });

  it("formats fractions and percentages", () => {
    expect(formatPercent(0.925)).toBe("92.5%");
    expect(formatPercent(92.5)).toBe("92.5%");
    expect(formatPercent(undefined)).toBe("—");
  });

  it("truncates and title-cases", () => {
    expect(truncate("abcdef", 4)).toBe("abc…");
    expect(truncate("abc", 10)).toBe("abc");
    expect(titleCase("bot_detected-now")).toBe("Bot Detected Now");
  });

  it("joins class names conditionally", () => {
    expect(cn("a", false, "b", null, undefined)).toBe("a b");
  });
});
