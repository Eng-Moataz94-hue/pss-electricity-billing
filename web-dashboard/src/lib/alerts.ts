// G1: ملخص التنبيهات المفتوحة لشارة القائمة الجانبية — دوال خالصة قابلة للاختبار.
// العدّاد يعتمد على صفحة واحدة (200 سجل كحد أقصى للـ API)؛ عند بلوغ الحد نعرض «+» بصدق
// بدل الادعاء برقم نهائي غير معروف.
export const OPEN_ALERTS_LIMIT = 200;

export interface AlertLite { is_resolved: boolean | null }

export interface OpenAlertsSummary { count: number; capped: boolean }

export function openAlertSummary(rows: AlertLite[], limit: number = OPEN_ALERTS_LIMIT): OpenAlertsSummary {
  const open = rows.filter((row) => !row.is_resolved).length;
  return { count: open, capped: rows.length >= limit };
}

/** نص الشارة؛ null يعني لا شارة (صفر تنبيهات مفتوحة). */
export function alertBadgeText(count: number, capped: boolean): string | null {
  if (!Number.isFinite(count) || count <= 0) return null;
  return capped ? `${count}+` : String(count);
}
