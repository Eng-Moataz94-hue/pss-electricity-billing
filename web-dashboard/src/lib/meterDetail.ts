// G3: تفاصيل العداد — دوال عرض القيم المخزَّنة فقط.
// كل قيمة غير موجودة في القاعدة تُعرض «غير متوفر»؛ لا نعرض أطوار B/C ولا phase_loss
// لأن المخطط يخزّن طورًا واحدًا فقط (voltage_ua, current_ia, power_factor).
import { CONNECTED_AFTER_SECONDS, isMeterConnected } from "./day3";
import { fmtAden } from "./day3";

export const NOT_AVAILABLE = "غير متوفر";

export interface StoredReading {
  voltage_ua: string | null;
  current_ia: string | null;
  power_factor: string | null;
  recorded_at: string | null;
  reading_source: string;
  current_reading_kwh: string;
  consumed_kwh: string;
}

export interface MeterDetailPayload {
  meter: {
    meter_id: string;
    meter_serial: string;
    meter_model: string;
    ct_ratio: string;
    pt_ratio: string;
    iot_device_name: string | null;
    is_feeder_meter: boolean | null;
    last_seen_at: string | null;
    rssi: number | null;
    relay_status: string | null;
    status: string | null;
    subscription_id: string | null;
    box_id: string | null;
  };
  last_reading: StoredReading | null;
  has_readings: boolean;
  stored_fields_missing: string[];
}

export interface DetailRow { key: string; label: string; value: string; available: boolean }

/** تقليم أصفار Decimal القادمة من القاعدة نصًا (بلا تحويل إلى float): "231.4000000000" → "231.4". */
export function trimDecimal(value: string | null | undefined): string | null {
  if (value === null || value === undefined) return null;
  const text = String(value).trim();
  if (!/^-?\d+(\.\d+)?$/.test(text)) return text === "" ? null : text;
  if (!text.includes(".")) return text;
  const trimmed = text.replace(/0+$/, "").replace(/\.$/, "");
  return trimmed === "" || trimmed === "-" ? "0" : trimmed;
}

function unit(value: string | null | undefined, suffix: string): { value: string; available: boolean } {
  const clean = trimDecimal(value);
  if (clean === null || clean === "") return { value: NOT_AVAILABLE, available: false };
  return { value: suffix ? `${clean} ${suffix}` : clean, available: true };
}

/** صفوف القيم الكهربائية المخزَّنة (طور واحد) — الغائب «غير متوفر» دائمًا. */
export function electricalRows(reading: StoredReading | null): DetailRow[] {
  const voltage = unit(reading?.voltage_ua, "V");
  const current = unit(reading?.current_ia, "A");
  const pf = unit(reading?.power_factor, "");
  return [
    { key: "voltage_ua", label: "الجهد (طور A)", ...voltage },
    { key: "current_ia", label: "التيار (طور A)", ...current },
    { key: "power_factor", label: "معامل القدرة", ...pf },
  ];
}

/** حالة الاتصال محسوبة من آخر ظهور مخزَّن، مع توضيح أن القيمة قد تكون غير متوفرة. */
export function connectionState(lastSeenAt: string | null, nowMs: number): {
  label: string; online: boolean; lastSeenLabel: string; available: boolean;
} {
  const available = !!lastSeenAt && !Number.isNaN(Date.parse(lastSeenAt));
  return {
    label: available ? (isMeterConnected(lastSeenAt, nowMs) ? "متصل" : "غير متصل") : NOT_AVAILABLE,
    online: available ? isMeterConnected(lastSeenAt, nowMs) : false,
    lastSeenLabel: available ? fmtAden(lastSeenAt) : NOT_AVAILABLE,
    available,
  };
}

/** تلميح الحد الزمني المستخدم في حساب الاتصال (360 ثانية) — للشفافية مع المستخدم. */
export const CONNECTION_WINDOW_HINT = `متصل إن ظهر خلال ${CONNECTED_AFTER_SECONDS} ثانية`;

/** القيم التي يجب أن تظهر «غير متوفر» لهذه الاستجابة. */
export function unavailableFields(payload: MeterDetailPayload): string[] {
  return [...payload.stored_fields_missing];
}
