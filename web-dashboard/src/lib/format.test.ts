import { describe, expect, it } from "vitest";
import { errorText } from "./api";
import { formatDate, formatMoney, remaining } from "./format";

describe("format", () => {
  it("formats money", () => {
    expect(formatMoney("1234.5")).toBe("1,234.50");
    expect(formatMoney(null)).toBe("-");
    expect(formatMoney("abc")).toBe("-");
  });
  it("formats dates", () => {
    expect(formatDate("2026-12-05T10:00:00Z")).toBe("2026-12-05");
    expect(formatDate(undefined)).toBe("-");
  });
  it("remaining is never negative", () => {
    expect(remaining(100, 30)).toBe(70);
    expect(remaining(100, 130)).toBe(0);
  });
  it("maps api errors", () => {
    expect(errorText(403, null)).toContain("صلاحية");
    expect(errorText(500, null)).toBe("خطأ (500)");
    expect(errorText(400, { detail: "x" })).toBe("x");
  });
});
