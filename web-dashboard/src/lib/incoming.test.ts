// G2: اختبارات بطاقة «آخر القراءات الواردة» — الترتيب والوسم الصادق للمصدر.
import { describe, expect, it } from "vitest";
import {
  LATEST_READINGS_COUNT,
  LATEST_READINGS_POLL_MS,
  latestReadings,
  readingSourceKind,
  sourceClaimsRealDevice,
  sortTimestamp,
  sourceLabel,
  type IncomingReading,
} from "./incoming";

function row(id: string, at: string | null, source = "mqtt"): IncomingReading {
  return { reading_id: id, meter_id: "m1", current_reading_kwh: "10", consumed_kwh: "1", reading_source: source, is_exceptional: null, recorded_at: at };
}

describe("latestReadings", () => {
  it("يرتب الأحدث أولًا ويحدّ العدد", () => {
    const rows = [
      row("a", "2026-12-07T10:00:00Z"),
      row("c", "2026-12-07T12:00:00Z"),
      row("b", "2026-12-07T11:00:00Z"),
    ];
    expect(latestReadings(rows).map((r) => r.reading_id)).toEqual(["c", "b", "a"]);
    const many = Array.from({ length: 12 }, (_, i) => row(`r${i}`, `2026-12-07T10:${String(i).padStart(2, "0")}:00Z`));
    expect(latestReadings(many)).toHaveLength(LATEST_READINGS_COUNT);
    expect(latestReadings(many)[0].reading_id).toBe("r11");
  });

  it("لا ينهار مع تاريخ فارغ أو غير صالح", () => {
    const rows = [row("a", null), row("b", "not-a-date"), row("c", "2026-12-07T10:00:00Z")];
    expect(latestReadings(rows)[0].reading_id).toBe("c");
    expect(latestReadings([])).toEqual([]);
  });

  it("التاريخ غير الصالح يعامل كالأقدم لا كـ NaN", () => {
    expect(sortTimestamp(null)).toBe(0);
    expect(sortTimestamp("")).toBe(0);
    expect(sortTimestamp("not-a-date")).toBe(0);
    expect(sortTimestamp("2026-12-07T10:00:00Z")).toBeGreaterThan(0);
  });

  it("لا يعدّل المصفوفة الأصلية", () => {
    const rows = [row("a", "2026-12-07T10:00:00Z"), row("b", "2026-12-07T11:00:00Z")];
    latestReadings(rows);
    expect(rows.map((r) => r.reading_id)).toEqual(["a", "b"]);
  });
});

describe("source labelling (صدق العرض)", () => {
  it("يميّز mqtt عن manual", () => {
    expect(readingSourceKind("mqtt")).toBe("mqtt");
    expect(readingSourceKind("manual")).toBe("manual");
    expect(readingSourceKind("iot")).toBe("other");
    expect(readingSourceKind(null)).toBe("other");
  });
  it("mqtt يُعلَن كمحاكاة لا كعداد ميداني", () => {
    expect(sourceLabel("mqtt")).toBe("MQTT (محاكٍ)");
    expect(sourceLabel("mqtt")).not.toContain("عداد");
    expect(sourceLabel("manual")).toBe("إدخال يدوي");
    expect(sourceLabel("weird")).toContain("غير معروف");
    expect(sourceLabel(null)).toBe("غير معروف");
  });
  it("لا مصدر يدّعي جهازًا حقيقيًا", () => {
    for (const source of ["mqtt", "manual", "iot", "", null]) {
      expect(sourceClaimsRealDevice(source)).toBe(false);
    }
  });
  it("دورة الاستقصاء 10 ثوانٍ (بلا WebSocket)", () => {
    expect(LATEST_READINGS_POLL_MS).toBe(10_000);
  });
});
