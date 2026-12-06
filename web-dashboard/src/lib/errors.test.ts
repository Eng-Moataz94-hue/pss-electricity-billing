import { describe, expect, it } from "vitest";
import { ApiError, hasPermission, type Identity } from "./api";
import { mapServerError } from "./errors";

const me: Identity = {
  user_id: "1", email: null, username: "u", full_name: "U",
  is_super_admin: false, roles: ["company_employee"],
  permissions: ["network.view", "network.manage"], station_ids: [],
};

describe("mapServerError (D3)", () => {
  it("422 يربط الأخطاء بالحقول من details", () => {
    const err = new ApiError(422, "بيانات الطلب غير صحيحة", [
      { field: "station_code", message: "Field required" },
      { field: "fixed_fee_1phase", message: "Input should be greater than or equal to 0" },
    ]);
    const m = mapServerError(err);
    expect(m.fieldErrors.station_code).toBeTruthy();
    expect(m.fieldErrors.fixed_fee_1phase).toBeTruthy();
    expect(m.formMessage).toBe("تحقق من الحقول المحددة");
  });
  it("422 بلا details يعيد رسالة الخادم", () => {
    const m = mapServerError(new ApiError(422, "بيانات الطلب غير صحيحة"));
    expect(m.formMessage).toBe("بيانات الطلب غير صحيحة");
    expect(m.fieldErrors).toEqual({});
  });
  it("409 يستخدم رسالة الكود المكرر عند تمريرها", () => {
    const m = mapServerError(new ApiError(409, "conflict"), { duplicateMessage: "الكود مستخدم من قبل" });
    expect(m.formMessage).toBe("الكود مستخدم من قبل");
  });
  it("403 رسالة صلاحيات عربية", () => {
    expect(mapServerError(new ApiError(403, "x")).formMessage).toBe("ليست لديك صلاحية لهذا الإجراء");
  });
  it("5xx رسالة عامة", () => {
    expect(mapServerError(new ApiError(500, "x")).formMessage).toBe("خطأ في الخادم، حاول لاحقًا");
  });
  it("خطأ غير ApiError يعني مشكلة اتصال", () => {
    expect(mapServerError(new Error("network")).formMessage).toBe("تعذر الاتصال بالخادم");
  });
});

describe("hasPermission لإخفاء الأزرار (D5)", () => {
  it("يظهر الزر لمن يملك الصلاحية", () => {
    expect(hasPermission(me, "network.manage")).toBe(true);
  });
  it("يخفي الزر لمن لا يملكها", () => {
    expect(hasPermission(me, "tariffs.manage")).toBe(false);
  });
  it("المدير الأعلى يرى كل شيء", () => {
    expect(hasPermission({ ...me, is_super_admin: true }, "tariffs.manage")).toBe(true);
  });
  it("بلا صلاحية مطلوبة يظهر دائمًا", () => {
    expect(hasPermission(me, undefined)).toBe(true);
  });
});
