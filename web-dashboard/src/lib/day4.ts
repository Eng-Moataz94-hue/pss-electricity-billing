import { currentI18nLanguage } from "../i18n";
// مساعدات اليوم 4: تنسيق الأرقام والتواريخ، واشتقاق القراءة السابقة كما يفعل الخادم.
// المبالغ تبقى نصوصًا قادمة من الخادم؛ التنسيق يعمل على النص دون float. الخادم هو المرجع.
export const INVOICE_STATUS: Record<string, string> = {
  issued: "صادرة", partially_paid: "مدفوعة جزئيًا", paid: "مدفوعة", overdue: "متأخرة", void: "ملغاة",
};
export function fmtAmount(v: string | number | null | undefined): string {
  if (v === null || v === undefined || v === "") return "-";
  const s = String(v).trim();
  const m = /^(-?)(\d+)(?:\.(\d+))?$/.exec(s);
  if (!m) return s;
  const frac = (m[3] ?? "").replace(/0+$/, "");
  const int = m[2].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${m[1]}${int}${frac ? "." + frac : ""}`;
}
/** Sum decimal strings without introducing IEEE-754 floating-point artifacts. */
export function sumDecimalStrings(values: Array<string | number | null | undefined>): string {
  const parsed = values.map((value) => {
    const raw = value === null || value === undefined ? "" : String(value).trim();
    const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(raw);
    return match ? { negative: match[1] === "-", integer: match[2], fraction: match[3] ?? "" } : null;
  }).filter((item): item is { negative: boolean; integer: string; fraction: string } => item !== null);
  const scale = Math.min(18, parsed.reduce((max, item) => Math.max(max, item.fraction.length), 0));
  const factor = 10n ** BigInt(scale);
  const total = parsed.reduce((sum, item) => {
    const fraction = item.fraction.slice(0, scale).padEnd(scale, "0");
    const magnitude = BigInt(item.integer) * factor + BigInt(fraction || "0");
    return sum + (item.negative ? -magnitude : magnitude);
  }, 0n);
  const negative = total < 0n;
  const magnitude = (negative ? -total : total).toString().padStart(scale + 1, "0");
  const integer = scale ? magnitude.slice(0, -scale) : magnitude;
  const fraction = scale ? magnitude.slice(-scale).replace(/0+$/, "") : "";
  return (negative ? "-" : "") + integer + (fraction ? "." + fraction : "");
}
export const fmtRiyal = (v: string | number | null | undefined) => (v === null || v === undefined || v === "" ? "-" : `${fmtAmount(v)} ${currentI18nLanguage() === "ar" ? "ريال" : "YER"}`);
export function fmtDateAden(iso: string | null | undefined): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "-";
  return d.toLocaleDateString(currentI18nLanguage() === "ar" ? "ar-YE" : "en-GB", { timeZone: "Asia/Aden" });
}
export function fmtDateTimeAden(iso: string | null | undefined): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "-";
  return d.toLocaleString(currentI18nLanguage() === "ar" ? "ar-YE" : "en-GB", { timeZone: "Asia/Aden", hour12: false });
}
// "2026-11-30T12:00" (توقيت عدن) إلى ISO بإزاحة +03:00 للإرسال (التخزين UTC في الخادم).
export function adenLocalToIso(local: string): string | undefined {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(local)) return undefined;
  return `${local}:00+03:00`;
}
export interface PeriodLite { period_id: string; period_code: string; start_date: string; end_date: string; status: string | null; station_id: string }
// الخادم يستخدم تاريخ UTC لوقت القراءة (recorded_at.date()) ويستثني الفترات المغلقة.
export function periodForInstant(periods: PeriodLite[], stationId: string, iso: string): PeriodLite | undefined {
  const day = new Date(iso).toISOString().slice(0, 10);
  return periods.find((p) => p.station_id === stationId && p.status !== "closed" && p.start_date <= day && p.end_date >= day);
}
export interface ReadingLite { meter_id: string; current_reading_kwh: string; recorded_at: string | null }
export function derivePrevious(readings: ReadingLite[], initial: string | null | undefined): string {
  const mine = [...readings].sort((a, b) => Date.parse(b.recorded_at ?? "0") - Date.parse(a.recorded_at ?? "0"));
  if (mine.length) return mine[0].current_reading_kwh;
  return initial ?? "0";
}
export function previewConsumption(prev: string, cur: string, ct: string): { consumed: number; exceptional: boolean } {
  const p = Number(prev), c = Number(cur), k = Number(ct);
  if (![p, c, k].every(Number.isFinite)) return { consumed: 0, exceptional: false };
  return c < p ? { consumed: 0, exceptional: true } : { consumed: (c - p) * k, exceptional: false };
}
export function shortHash(h: string | null | undefined): string {
  return h ? `${h.slice(0, 8)}…${h.slice(-6)}` : "-";
}
