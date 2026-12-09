// G5: مساعدات إضافات التقارير — دوال خالصة.
// نسبة التحصيل تصل نصًا عشريًا (Decimal) من الخادم؛ لا نحولها إلى float للتحقق من صحتها.
import { fmtAmount } from "./day4";

export const ALERT_TYPE_LABELS: Record<string, string> = {
  reading_regression: "تراجع القراءة",
  consumption_spike: "قفزة استهلاك",
  meter_silent: "عداد صامت",
};

/** نص نسبة التحصيل: «—» عند عدم وجود مستحق، وإلا القيمة مع %. */
export function collectionRateText(rate: string | null | undefined): string {
  if (rate === null || rate === undefined || rate === "") return "—";
  const numeric = Number(rate);
  return Number.isFinite(numeric) ? `${fmtAmount(rate)}%` : `${rate}%`;
}

export interface AlertCounts { open: number; resolved: number }
export interface AlertsSummary { by_type: Record<string, AlertCounts>; totals: AlertCounts }

export interface AlertSummaryRow { key: string; label: string; open: number; resolved: number; total: number }

/** صفوف جدول ملخص التنبيهات مرتّبة تنازليًا بالإجمالي، ثم أبجديًا بالنوع للثبات. */
export function alertSummaryRows(summary: AlertsSummary | null | undefined): AlertSummaryRow[] {
  if (!summary) return [];
  return Object.entries(summary.by_type)
    .map(([type, counts]) => ({
      key: type,
      label: ALERT_TYPE_LABELS[type] ?? type,
      open: counts.open,
      resolved: counts.resolved,
      total: counts.open + counts.resolved,
    }))
    // الترتيب: الإجمالي تنازليًا، ثم المفتاح الأصلي (ثابت وبلا اعتماد على اللغة).
    .sort((a, b) => b.total - a.total || a.key.localeCompare(b.key, "en"));
}

export interface BoxConsumptionRow { box_code: string; neighborhood: string | null; kwh: string }

/** صفوف الاستهلاك حسب الصندوق مع نص «غير متوفر» للحي الغائب. */
export function boxRows(rows: BoxConsumptionRow[] | null | undefined): { code: string; neighborhood: string; kwh: string }[] {
  return (rows ?? []).map((row) => ({
    code: row.box_code,
    neighborhood: row.neighborhood ?? "غير متوفر",
    kwh: row.kwh,
  }));
}
