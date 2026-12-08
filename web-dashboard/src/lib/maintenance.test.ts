// G6: اختبارات «تسجيل فحص» — بناء جسم POST /maintenance/ الموجود وأهلية الزر.
import { describe, expect, it } from "vitest";
import {
  INSPECTION_ACTION_TYPE, canRecordInspection, maintenanceBody,
} from "./maintenance";

const alert = {
  alert_id: "a1", meter_id: "m1", alert_type: "meter_silent",
  message: "لم يرسل العداد SIM-0003 قراءة خلال 15 دقيقة",
};

describe("maintenanceBody", () => {
  it("يستخدم ملاحظة المستخدم عند كتابتها", () => {
    expect(maintenanceBody(alert, "  تم شد الوصلات  ")).toEqual({
      meter_id: "m1", action_type: INSPECTION_ACTION_TYPE, notes: "تم شد الوصلات",
    });
  });
  it("يبني ملاحظة عربية من التنبيه عند تركها فارغة (notes إلزامية في الخادم)", () => {
    const body = maintenanceBody(alert, "   ");
    expect(body.notes.length).toBeGreaterThan(0);
    expect(body.notes).toContain("meter_silent");
    expect(body.notes).toContain("SIM-0003");
    expect(body.action_type).toBe("فحص ميداني");
  });
  it("لا يرسل حقولًا زائدة على المطلوب", () => {
    expect(Object.keys(maintenanceBody(alert, "x")).sort()).toEqual(["action_type", "meter_id", "notes"]);
  });
  it("يقيّد طول الملاحظة التلقائية", () => {
    const long = { ...alert, message: "ط".repeat(2000) };
    expect(maintenanceBody(long, "").notes.length).toBeLessThanOrEqual(900);
  });
});

describe("canRecordInspection", () => {
  it("يتطلب صلاحية maintenance.manage وعدادًا", () => {
    expect(canRecordInspection(true, alert)).toBe(true);
    expect(canRecordInspection(false, alert)).toBe(false);
    expect(canRecordInspection(true, { meter_id: null })).toBe(false);
    expect(canRecordInspection(true, {})).toBe(false);
  });
});
