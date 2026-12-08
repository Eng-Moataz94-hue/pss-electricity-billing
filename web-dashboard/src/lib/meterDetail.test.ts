// G3: اختبارات عرض تفاصيل العداد — المخزَّن فقط، والغائب «غير متوفر»، ولا أطوار B/C.
import { describe, expect, it } from "vitest";
import {
  CONNECTION_WINDOW_HINT,
  NOT_AVAILABLE,
  connectionState,
  electricalRows,
  trimDecimal,
  unavailableFields,
  type MeterDetailPayload,
  type StoredReading,
} from "./meterDetail";

const reading: StoredReading = {
  voltage_ua: "231.4", current_ia: "5.62", power_factor: "0.97",
  recorded_at: "2026-12-07T09:30:00Z", reading_source: "mqtt",
  current_reading_kwh: "140", consumed_kwh: "40",
};

describe("electricalRows", () => {
  it("يعرض القيم المخزّنة بالوحدات", () => {
    const rows = electricalRows(reading);
    expect(rows.map((r) => [r.key, r.value, r.available])).toEqual([
      ["voltage_ua", "231.4 V", true],
      ["current_ia", "5.62 A", true],
      ["power_factor", "0.97", true],
    ]);
  });
  it("القيم الغائبة تُعرض «غير متوفر» لا صفرًا ولا شرطة غامضة", () => {
    const rows = electricalRows({ ...reading, voltage_ua: null, current_ia: null, power_factor: null });
    expect(rows.every((r) => r.value === NOT_AVAILABLE && !r.available)).toBe(true);
  });
  it("بلا قراءة إطلاقًا تبقى كل القيم غير متوفرة", () => {
    const rows = electricalRows(null);
    expect(rows).toHaveLength(3);
    expect(rows.every((r) => !r.available)).toBe(true);
  });
  it("لا يعرض أي طور غير مخزَّن", () => {
    const keys = electricalRows(reading).map((r) => r.key);
    expect(keys.some((k) => /_ub|_uc|_ib|_ic|phase/.test(k))).toBe(false);
  });
});

describe("trimDecimal", () => {
  it("يقصّر أصفار Decimal القادمة من القاعدة نصًا", () => {
    expect(trimDecimal("231.4000000000")).toBe("231.4");
    expect(trimDecimal("5.6200000000")).toBe("5.62");
    expect(trimDecimal("1.0000000000")).toBe("1");
    expect(trimDecimal("0.9700000000")).toBe("0.97");
    expect(trimDecimal("100")).toBe("100");
    expect(trimDecimal("-2.50")).toBe("-2.5");
    expect(trimDecimal("0.0000000000")).toBe("0");
  });
  it("يعيد null للغائب ويعيد النص كما هو إن لم يكن رقميًا", () => {
    expect(trimDecimal(null)).toBeNull();
    expect(trimDecimal(undefined)).toBeNull();
    expect(trimDecimal("")).toBeNull();
    expect(trimDecimal("غير متوفر")).toBe("غير متوفر");
  });
});

describe("connectionState", () => {
  const now = Date.parse("2026-12-07T10:00:00Z");
  it("يعرض آخر ظهور وحالة الاتصال عند توفرهما", () => {
    const state = connectionState("2026-12-07T09:59:00Z", now);
    expect(state.available).toBe(true);
    expect(state.online).toBe(true);
    expect(state.label).toBe("متصل");
    expect(state.lastSeenLabel).not.toBe(NOT_AVAILABLE);
  });
  it("يحسب غير المتصل بعد نافذة 360 ثانية", () => {
    const state = connectionState("2026-12-07T09:50:00Z", now);
    expect(state.online).toBe(false);
    expect(state.label).toBe("غير متصل");
  });
  it("آخر ظهور غائب أو غير صالح ⇒ غير متوفر", () => {
    for (const value of [null, "", "not-a-date"]) {
      const state = connectionState(value, now);
      expect(state.available).toBe(false);
      expect(state.label).toBe(NOT_AVAILABLE);
      expect(state.lastSeenLabel).toBe(NOT_AVAILABLE);
    }
  });
  it("يصرّح بنافذة الاتصال", () => {
    expect(CONNECTION_WINDOW_HINT).toContain("360");
  });
});

describe("unavailableFields", () => {
  it("يعيد ما صرّح به الخادم فقط بلا اختلاق", () => {
    const payload = {
      meter: { last_seen_at: null } as MeterDetailPayload["meter"],
      last_reading: null, has_readings: false,
      stored_fields_missing: ["voltage_ua", "rssi"],
    };
    expect(unavailableFields(payload)).toEqual(["voltage_ua", "rssi"]);
  });
});
