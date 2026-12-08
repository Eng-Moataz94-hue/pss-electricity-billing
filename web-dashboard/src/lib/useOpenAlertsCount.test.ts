import { describe, expect, it } from "vitest";
import { countOpenAlerts } from "./useOpenAlertsCount";

describe("countOpenAlerts (G1)", () => {
  it("counts false and null as open, true as resolved", () => {
    expect(countOpenAlerts([
      { is_resolved: false },
      { is_resolved: null },
      { is_resolved: true },
      { is_resolved: false },
    ])).toBe(3);
  });
  it("returns 0 for an empty list (no badge)", () => {
    expect(countOpenAlerts([])).toBe(0);
  });
});
