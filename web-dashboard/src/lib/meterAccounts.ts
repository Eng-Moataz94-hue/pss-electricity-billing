// G4: تبويب «حسابات العدادات» — دوال خالصة للعرض والاختبار.
// كل المبالغ نصوص Decimal من الخادم؛ لا نحولها إلى float لعرضها.
// التقدير معروض كـ«قيمة تقديرية» دائمًا؛ المرجع النهائي هو الخادم عند الإصدار.
import { fmtAmount, sumDecimalStrings } from "./day4";

export interface MeterAccount {
  subscription_id: string;
  subscriber_id: string;
  station_id: string;
  account_number: string;
  subscriber_code: string | null;
  subscriber_name: string | null;
  meter_id: string | null;
  meter_serial: string | null;
  tariff_id: string;
  tariff_name: string | null;
  reading_id: string | null;
  period_id: string | null;
  period_code: string | null;
  consumed_kwh: string;
  unbilled_kwh: string;
  estimated_amount: string | null;
  estimated_breakdown: Array<{ slab_order: number; kwh: string; price_per_kwh: string; amount: string }>;
  arrears: string;
  paid: string;
  due: string;
  estimation_unavailable_reason: string | null;
  invoice_id: string | null;
  invoice_number: string | null;
}

export const ESTIMATE_REASONS: Record<string, string> = {
  tariff_missing: "التعرفة غير موجودة",
  tariff_has_no_slabs: "التعرفة بلا شرائح",
};

export function estimateLabel(row: MeterAccount): string {
  if (row.estimated_amount === null) {
    const reason = row.estimation_unavailable_reason;
    return reason ? `غير متاحة (${ESTIMATE_REASONS[reason] ?? reason})` : "غير متاحة";
  }
  return fmtAmount(row.estimated_amount);
}

/** هل يمكن إصدار فاتورة من هذا السطر؟ يحتاج قراءة غير مفوترة + تقدير متاح. */
export function canIssueFrom(row: MeterAccount): boolean {
  return !!row.reading_id && !!row.period_id && row.estimated_amount !== null && row.unbilled_kwh !== "0";
}

export const ACCOUNT_TABS = [
  { value: "invoices", label: "الفواتير" },
  { value: "meter-accounts", label: "حسابات العدادات" },
] as const;
export type AccountTab = (typeof ACCOUNT_TABS)[number]["value"];

/** ملخص أعلى التبويب: مجموع ما لم يُفوتر ومجموع المطلوب — بجمع نصوص Decimal موجود. */
export function summarizeAccounts(rows: MeterAccount[]): { unbilled: string; due: string; arrears: string } {
  return {
    unbilled: sumDecimalStrings(rows.map((row) => row.unbilled_kwh)),
    due: sumDecimalStrings(rows.map((row) => row.due)),
    arrears: sumDecimalStrings(rows.map((row) => row.arrears)),
  };
}
