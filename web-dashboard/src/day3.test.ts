import { describe, expect, it } from "vitest";
import { CONNECTED_AFTER_SECONDS, isMeterConnected, isValidYemeniMobile } from "./lib/day3";

describe("isValidYemeniMobile", () => {
  it("يقبل 9 أرقام تبدأ بـ7", () => {
    expect(isValidYemeniMobile("771234567")).toBe(true);
    expect(isValidYemeniMobile("700000000")).toBe(true);
  });
  it("يرفض الصيغ غير اليمنية", () => {
    expect(isValidYemeniMobile("171234567")).toBe(false);
    expect(isValidYemeniMobile("77123456")).toBe(false);
    expect(isValidYemeniMobile("7712345678")).toBe(false);
    expect(isValidYemeniMobile("+967771234567")).toBe(false);
    expect(isValidYemeniMobile("")).toBe(false);
  });
});

describe("isMeterConnected", () => {
  const now = Date.parse("2026-12-06T00:00:00Z");
  it("متصل خلال الحد (360 ثانية)", () => {
    expect(isMeterConnected("2026-12-05T23:58:00Z", now)).toBe(true); // قبل دقيقتين
    expect(isMeterConnected("2026-12-05T23:54:01Z", now)).toBe(true); // قبل 359 ثانية
  });
  it("غير متصل بعد الحد أو بلا ظهور", () => {
    expect(isMeterConnected("2026-12-05T23:53:00Z", now)).toBe(false); // قبل 7 دقائق
    expect(isMeterConnected(null, now)).toBe(false);
    expect(isMeterConnected("not-a-date", now)).toBe(false);
  });
  it("الحد ثابت 360 ثانية (3 × 120)", () => {
    expect(CONNECTED_AFTER_SECONDS).toBe(360);
  });
});
