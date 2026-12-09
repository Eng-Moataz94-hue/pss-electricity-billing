// G1: اختبارات دوال شارة التنبيهات المفتوحة (دوال خالصة، بلا شبكة).
import { describe, expect, it } from "vitest";
import { alertBadgeText, openAlertSummary, OPEN_ALERTS_LIMIT } from "./alerts";

describe("openAlertSummary", () => {
  it("يعدّ التنبيهات غير المحلولة فقط", () => {
    const rows = [
      { is_resolved: false }, { is_resolved: null }, { is_resolved: true },
    ];
    expect(openAlertSummary(rows)).toEqual({ count: 2, capped: false });
  });
  it("لا يعدّ شيئًا عند قائمة فارغة", () => {
    expect(openAlertSummary([])).toEqual({ count: 0, capped: false });
  });
  it("يعلّم الوصول إلى حد الصفحة (capped) بصدق", () => {
    const rows = Array.from({ length: OPEN_ALERTS_LIMIT }, () => ({ is_resolved: false }));
    expect(openAlertSummary(rows)).toEqual({ count: OPEN_ALERTS_LIMIT, capped: true });
    expect(openAlertSummary(rows.slice(0, 3))).toEqual({ count: 3, capped: false });
  });
});

describe("alertBadgeText", () => {
  it("يخفي الشارة عند صفر تنبيهات", () => {
    expect(alertBadgeText(0, false)).toBeNull();
    expect(alertBadgeText(-1, false)).toBeNull();
    expect(alertBadgeText(Number.NaN, false)).toBeNull();
  });
  it("يعرض الرقم، ويضيف + عند بلوغ حد الصفحة", () => {
    expect(alertBadgeText(3, false)).toBe("3");
    expect(alertBadgeText(OPEN_ALERTS_LIMIT, true)).toBe(`${OPEN_ALERTS_LIMIT}+`);
  });
});
