// G5: اختبارات إضافات التقارير (نسبة التحصيل، الصفوف المرتّبة، صفوف الصناديق).
import { describe, expect, it } from "vitest";
import { alertSummaryRows, boxRows, collectionRateText } from "./reportExtras";

describe("collectionRateText", () => {
  it("يعرض النسبة كما وردت من الخادم مع %", () => {
    expect(collectionRateText("75.00")).toBe("75%");
    expect(collectionRateText("33.33")).toBe("33.33%");
    expect(collectionRateText("150.00")).toBe("150%");
  });
  it("يعرض «—» عند غياب المستحق بدل Infinity أو NaN", () => {
    expect(collectionRateText(null)).toBe("—");
    expect(collectionRateText(undefined)).toBe("—");
    expect(collectionRateText("")).toBe("—");
  });
});

describe("alertSummaryRows", () => {
  it("يرتّب حسب الإجمالي تنازليًا ويترجم الأنواع", () => {
    const rows = alertSummaryRows({
      by_type: {
        meter_silent: { open: 1, resolved: 1 },
        reading_regression: { open: 5, resolved: 0 },
        custom_type: { open: 0, resolved: 2 },
      },
      totals: { open: 6, resolved: 3 },
    });
    // التعادل (2) يُحسم بالمفتاح الأصلي لا باللغة: custom_type قبل meter_silent
    expect(rows.map((r) => [r.key, r.label, r.total])).toEqual([
      ["reading_regression", "تراجع القراءة", 5],
      ["custom_type", "custom_type", 2],
      ["meter_silent", "عداد صامت", 2],
    ]);
  });
  it("يتعامل مع الفراغ", () => {
    expect(alertSummaryRows(null)).toEqual([]);
    expect(alertSummaryRows({ by_type: {}, totals: { open: 0, resolved: 0 } })).toEqual([]);
  });
});

describe("boxRows", () => {
  it("يستبدل الحي الغائب بـ«غير متوفر»", () => {
    const rows = boxRows([
      { box_code: "BOX-1", neighborhood: "حي", kwh: "12" },
      { box_code: "—", neighborhood: null, kwh: "3" },
    ]);
    expect(rows[0].neighborhood).toBe("حي");
    expect(rows[1].neighborhood).toBe("غير متوفر");
  });
  it("يتعامل مع الفراغ", () => {
    expect(boxRows(null)).toEqual([]);
  });
});
