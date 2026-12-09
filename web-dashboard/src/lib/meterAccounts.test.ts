// G4: اختبارات تبويب «حسابات العدادات» — العرض، وأهلية الإصدار، والجمع الدقيق.
import { describe, expect, it } from "vitest";
import {
  canIssueFrom, estimateLabel, summarizeAccounts, type MeterAccount,
} from "./meterAccounts";

function account(overrides: Partial<MeterAccount> = {}): MeterAccount {
  return {
    subscription_id: "s1", subscriber_id: "p1", station_id: "st1", account_number: "ACC-1",
    subscriber_code: "SUB-1", subscriber_name: "مشترك", meter_id: "m1", meter_serial: "SIM-1",
    tariff_id: "t1", tariff_name: "عامة", reading_id: "r1", period_id: "pr1", period_code: "2026-12",
    consumed_kwh: "200", unbilled_kwh: "200", estimated_amount: "9000",
    estimated_breakdown: [], arrears: "2000", paid: "1500", due: "2000",
    estimation_unavailable_reason: null, invoice_id: null, invoice_number: null,
    ...overrides,
  };
}

describe("estimateLabel", () => {
  it("يعرض مبلغًا منسقًا عند توفر التقدير", () => {
    expect(estimateLabel(account())).toBe("9,000");
  });
  it("يشرح سبب عدم توفر التقدير بدل صفر مضلل", () => {
    expect(estimateLabel(account({ estimated_amount: null, estimation_unavailable_reason: "tariff_missing" })))
      .toBe("غير متاحة (التعرفة غير موجودة)");
    expect(estimateLabel(account({ estimated_amount: null, estimation_unavailable_reason: "tariff_has_no_slabs" })))
      .toBe("غير متاحة (التعرفة بلا شرائح)");
    expect(estimateLabel(account({ estimated_amount: null }))).toBe("غير متاحة");
  });
});

describe("canIssueFrom", () => {
  it("يتطلب قراءة وفترة وتقديرًا متاحًا", () => {
    expect(canIssueFrom(account())).toBe(true);
    expect(canIssueFrom(account({ reading_id: null }))).toBe(false);
    expect(canIssueFrom(account({ period_id: null }))).toBe(false);
    expect(canIssueFrom(account({ estimated_amount: null }))).toBe(false);
  });
  it("لا يعرض إصدارًا حين لا يوجد استهلاك غير مفوتر", () => {
    expect(canIssueFrom(account({ unbilled_kwh: "0" }))).toBe(false);
  });
});

describe("summarizeAccounts", () => {
  it("يجمع نصوص Decimal بدقة بلا أخطاء عائمة", () => {
    const rows = [
      account({ unbilled_kwh: "0.1", due: "0.2", arrears: "10.05" }),
      account({ unbilled_kwh: "0.2", due: "0.1", arrears: "0.95" }),
    ];
    expect(summarizeAccounts(rows)).toEqual({ unbilled: "0.3", due: "0.3", arrears: "11" });
  });
  it("قائمة فارغة تعطي أصفارًا", () => {
    expect(summarizeAccounts([])).toEqual({ unbilled: "0", due: "0", arrears: "0" });
  });
});
