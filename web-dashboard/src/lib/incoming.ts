// G2: بطاقة «آخر القراءات الواردة» — دوال خالصة لاختيار آخر القراءات ووسم مصدرها بصدق.
// القاعدة الحالية تخزّن طورًا واحدًا فقط، وكل قراءات MQTT تأتي من محاكٍ (SIM-*)؛
// لذلك يُميَّز وسم mqtt عن manual دائمًا، مع توضيح أن mqtt = محاكاة الآن.
export const LATEST_READINGS_POLL_MS = 10_000;
export const LATEST_READINGS_COUNT = 6;

export interface IncomingReading {
  reading_id: string;
  meter_id: string;
  current_reading_kwh: string;
  consumed_kwh: string;
  reading_source: string;
  is_exceptional: boolean | null;
  recorded_at: string | null;
}

export type SourceKind = "mqtt" | "manual" | "other";

export function readingSourceKind(source: string | null | undefined): SourceKind {
  if (source === "mqtt") return "mqtt";
  if (source === "manual") return "manual";
  return "other";
}

/** الوسم العربي المعروض لكل مصدر؛ mqtt يُعلَن كمحاكاة لأن كل القراءات الحالية SIM-*. */
export function sourceLabel(source: string | null | undefined): string {
  switch (readingSourceKind(source)) {
    case "mqtt": return "MQTT (محاكٍ)";
    case "manual": return "إدخال يدوي";
    default: return source ? `غير معروف (${source})` : "غير معروف";
  }
}

/** هل وسم المصدر يفترض بيانات حقيقية؟ يجب أن يكون false دائمًا (صدق العرض). */
export function sourceClaimsRealDevice(source: string | null | undefined): boolean {
  return false;
}

/** طابع زمني رقمي آمن: التاريخ الفارغ أو غير الصالح يُعامل كالأقدم (0) بدل NaN. */
export function sortTimestamp(iso: string | null | undefined): number {
  const parsed = Date.parse(iso ?? "");
  return Number.isNaN(parsed) ? 0 : parsed;
}

export function latestReadings(
  rows: IncomingReading[],
  count = LATEST_READINGS_COUNT,
): IncomingReading[] {
  return [...rows]
    .sort((a, b) => sortTimestamp(b.recorded_at) - sortTimestamp(a.recorded_at))
    .slice(0, count);
}
