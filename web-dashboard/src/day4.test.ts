import { describe, expect, it } from "vitest";
import { adenLocalToIso, derivePrevious, fmtAmount, fmtRiyal, periodForInstant, previewConsumption, shortHash, sumDecimalStrings } from "./lib/day4";

describe("day4 helpers", () => {
  it("formats amounts from strings with thousands separators", () => {
    expect(fmtAmount("14750.00")).toBe("14,750");
    expect(fmtAmount("23000")).toBe("23,000");
    expect(fmtAmount("4100.50")).toBe("4,100.5");
    expect(fmtRiyal("2900.000")).toBe("2,900 ريال");
    expect(fmtAmount(null)).toBe("-");
  });
  it("sums decimal reading values without floating-point artifacts", () => {
    expect(sumDecimalStrings(["0.1", "0.2"])).toBe("0.3");
    expect(sumDecimalStrings(["1027.84", "0.000"])).toBe("1027.84");
    expect(fmtAmount(sumDecimalStrings(["1027.84", "0.00"]))).toBe("1,027.84");
    expect(sumDecimalStrings([])).toBe("0");
  });
  it("derives previous reading like the server (latest by recorded_at, else initial)", () => {
    const rs = [
      { meter_id: "m", current_reading_kwh: "120", recorded_at: "2026-11-30T09:00:00Z" },
      { meter_id: "m", current_reading_kwh: "200", recorded_at: "2026-12-02T09:00:00Z" },
    ];
    expect(derivePrevious(rs, "0")).toBe("200");
    expect(derivePrevious([], "5")).toBe("5");
    expect(derivePrevious([], null)).toBe("0");
  });
  it("flags reading below previous as exceptional with zero consumption", () => {
    expect(previewConsumption("200", "150", "1")).toEqual({ consumed: 0, exceptional: true });
    expect(previewConsumption("0", "350", "1")).toEqual({ consumed: 350, exceptional: false });
    expect(previewConsumption("0", "10", "40").consumed).toBe(400);
  });
  it("finds only the open period by UTC day", () => {
    const ps = [
      { period_id: "a", period_code: "2026-11", start_date: "2026-11-01", end_date: "2026-11-30", status: "open", station_id: "s" },
      { period_id: "b", period_code: "2026-12", start_date: "2026-12-01", end_date: "2026-12-31", status: "closed", station_id: "s" },
    ];
    expect(periodForInstant(ps, "s", "2026-11-30T09:00:00Z")?.period_code).toBe("2026-11");
    expect(periodForInstant(ps, "s", "2026-12-05T09:00:00Z")).toBeUndefined();
  });
  it("converts Aden local time to ISO with +03:00", () => {
    expect(adenLocalToIso("2026-11-30T12:00")).toBe("2026-11-30T12:00:00+03:00");
    expect(adenLocalToIso("bad")).toBeUndefined();
  });
  it("shortens chain hash", () => { expect(shortHash("a".repeat(64))).toMatch(/^a{8}…a{6}$/); });
});
