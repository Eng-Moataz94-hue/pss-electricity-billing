import { describe, expect, it } from "vitest";
import { calcBill, validateSlabs, type SlabInput } from "./tariffCalc";

const good: SlabInput[] = [
  { from_kwh: "0", to_kwh: "200", price_per_kwh: "30" },
  { from_kwh: "200", to_kwh: "400", price_per_kwh: "55" },
  { from_kwh: "400", to_kwh: null, price_per_kwh: "90" },
];

describe("validateSlabs (H5)", () => {
  it("شرائح سليمة بلا أخطاء", () => expect(validateSlabs(good)).toEqual([]));
  it("الأولى لا تبدأ من 0", () => {
    expect(validateSlabs([{ from_kwh: "10", to_kwh: "100", price_per_kwh: "30" }, { from_kwh: "100", to_kwh: null, price_per_kwh: "50" }]).join())
      .toContain("تبدأ من 0");
  });
  it("فجوة بين شريحتين", () => {
    const bad = [good[0], { from_kwh: "250", to_kwh: null, price_per_kwh: "55" }];
    expect(validateSlabs(bad).join()).toContain("فجوات");
  });
  it("تداخل بين شريحتين", () => {
    const bad = [good[0], { from_kwh: "150", to_kwh: null, price_per_kwh: "55" }];
    expect(validateSlabs(bad).join()).toContain("فجوات ولا تداخل");
  });
  it("الأخيرة مغلقة", () => {
    const bad = [good[0], { from_kwh: "200", to_kwh: "500", price_per_kwh: "55" }];
    expect(validateSlabs(bad).join()).toContain("الأخيرة يجب أن تكون بلا سقف");
  });
  it("غير الأخيرة مفتوحة", () => {
    const bad = [{ from_kwh: "0", to_kwh: null, price_per_kwh: "30" }, { from_kwh: "200", to_kwh: null, price_per_kwh: "55" }];
    expect(validateSlabs(bad).join()).toContain("سقف");
  });
  it("سعر صفر أو سالب", () => {
    const bad = [good[0], good[1], { from_kwh: "400", to_kwh: null, price_per_kwh: "0" }];
    expect(validateSlabs(bad).join()).toContain("أكبر من صفر");
  });
});

describe("calcBill (H3)", () => {
  it("مثال البرومبت: 350 kWh = 14250", () => {
    const r = calcBill(good, 350);
    expect(r.energy).toBe(14250);
    expect(r.lines).toHaveLength(2);
    expect(r.lines[0]).toMatchObject({ kwh: 200, price: 30, amount: 6000 });
    expect(r.lines[1]).toMatchObject({ kwh: 150, price: 55, amount: 8250 });
  });
  it("استهلاك داخل الشريحة الأولى", () => {
    expect(calcBill(good, 50).energy).toBe(1500);
  });
  it("استهلاك يتجاوز كل الشرائح يدخل المفتوحة", () => {
    const r = calcBill(good, 500);
    expect(r.energy).toBe(6000 + 11000 + 9000);
  });
  it("صفر استهلاك", () => expect(calcBill(good, 0).energy).toBe(0));
});
