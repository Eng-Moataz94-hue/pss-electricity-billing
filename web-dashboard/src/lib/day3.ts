// ثوابت ومساعدات شاشات اليوم 3. القيم النصية الحرة مسجلة في 03_DECISIONS.md.
export const OCCUPANCY_TYPES = [
  { value: "residential", label: "سكني" },
  { value: "commercial", label: "تجاري" },
  { value: "industrial", label: "صناعي" },
  { value: "governmental", label: "حكومي" },
];
export const BUDGET_MODES = [
  { value: "soft", label: "تنبيه فقط" },
  { value: "hard", label: "إيقاف عند الحد" },
];
export const SUBSCRIPTION_STATUSES = [
  { value: "active", label: "نشط" },
  { value: "suspended", label: "موقوف" },
  { value: "closed", label: "مغلق" },
];
// حد الاتصال: متصل إن مرّ على آخر ظهور أقل من 3 أضعاف فترة الإرسال (120s) = 360 ثانية.
export const CONNECTED_AFTER_SECONDS = 360;
export function isMeterConnected(lastSeenAt: string | null | undefined, nowMs: number): boolean {
  if (!lastSeenAt) return false;
  const t = Date.parse(lastSeenAt);
  if (Number.isNaN(t)) return false;
  return nowMs - t < CONNECTED_AFTER_SECONDS * 1000;
}
// تحقق واجهة فقط لصيغة الجوال اليمني (9 أرقام تبدأ بـ7)؛ الخادم هو المرجع.
export function isValidYemeniMobile(s: string): boolean {
  return /^7\d{8}$/.test(s.trim());
}
export function fmtAden(iso: string | null | undefined): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "-";
  return d.toLocaleString("en-GB", { timeZone: "Asia/Aden" });
}
