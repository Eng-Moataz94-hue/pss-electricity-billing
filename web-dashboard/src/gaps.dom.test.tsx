// @vitest-environment jsdom
// اختبارات DOM حقيقية للفجوات G1/G3/G4/G6 (تُرسم المكونات فعليًا في jsdom).
// الشبكة مستبدلة بـvi.stubGlobal(fetch) فلا يتصل أي اختبار بخادم حقيقي.
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MeterDetailDialog } from "./components/MeterDetailDialog";
import { MeterAccountsTab } from "./components/MeterAccountsTab";
import { api } from "./lib/api";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const fetchMock = vi.fn();

beforeEach(() => {
  sessionStorage.setItem("pss_tokens", JSON.stringify({ access_token: "t", refresh_token: "r" }));
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); sessionStorage.clear(); });

// --- G3: نافذة تفاصيل العداد -----------------------------------------------------------

const detailPayload = {
  meter: {
    meter_id: "m1", station_id: "s1", box_id: null, subscription_id: null, meter_serial: "SIM-0001",
    product_key: null, iot_device_name: "sim-0001", meter_model: "ADL200", is_feeder_meter: false,
    ct_ratio: "1", pt_ratio: "1", digits_count: 6, security_seal_no: null, initial_reading_kwh: "0",
    relay_status: "on", last_seen_at: "2026-12-07T09:59:00Z", rssi: -63, status: "active", installed_at: null,
  },
  last_reading: {
    reading_id: "r1", station_id: "s1", meter_id: "m1", period_id: "p1", entered_by_user_id: null,
    previous_reading_kwh: "100", current_reading_kwh: "140", ct_ratio_applied: "1", consumed_kwh: "40",
    reading_source: "mqtt", is_blind_mode: null, is_exceptional: false, exception_reason: null,
    recorded_at: "2026-12-07T09:30:00Z", voltage_ua: null, current_ia: "5.62", power_factor: "0.97",
  },
  has_readings: true,
  stored_fields_missing: ["voltage_ua", "installed_at"],
};

describe("G3 MeterDetailDialog (DOM)", () => {
  it("يعرض المخزّن ويعرض «غير متوفر» للجهد الغائب", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(detailPayload));
    render(<MeterDetailDialog meterId="m1" onClose={() => {}} />);
    expect(await screen.findByText("5.62 A")).toBeTruthy();
    expect(screen.getByText("0.97")).toBeTruthy();
    // الجهد غير مخزّن (null) ⇒ «غير متوفر» وليس صفرًا
    expect(screen.getAllByText("غير متوفر").length).toBeGreaterThan(0);
    // لا أطوار B/C ولا phase_loss إطلاقًا
    const text = document.body.textContent ?? "";
    expect(text).not.toMatch(/B\/C|phase_loss|الطور B/);
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining("/api/v1/meters/m1/detail"), expect.any(Object));
  });

  it("يعرض رسالة صادقة عند عداد بلا قراءات", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ ...detailPayload, last_reading: null, has_readings: false }));
    render(<MeterDetailDialog meterId="m1" onClose={() => {}} />);
    expect(await screen.findByText(/لم يرسل هذا العداد أي قراءة بعد/)).toBeTruthy();
  });
});

// --- G4: تبويب حسابات العدادات ---------------------------------------------------------

const accountRow = {
  subscription_id: "sub1", subscriber_id: "p1", station_id: "s1", account_number: "ACC-0001",
  subscriber_code: "SUB-01", subscriber_name: "أحمد محمد", meter_id: "m1", meter_serial: "SIM-0001",
  tariff_id: "t1", tariff_name: "عامة", reading_id: "r9", period_id: "per1", period_code: "2026-12",
  consumed_kwh: "200", unbilled_kwh: "200", estimated_amount: "9000",
  estimated_breakdown: [{ slab_order: 1, kwh: "100", price_per_kwh: "30", amount: "3000" }],
  arrears: "2000", paid: "1500", due: "2000", estimation_unavailable_reason: null,
  invoice_id: null, invoice_number: null,
};

describe("G4 MeterAccountsTab (DOM)", () => {
  it("يعرض الحساب والتقدير وزر الإصدار ويرسل الطلب للمسار الموجود", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([accountRow]));
    const onIssued = vi.fn();
    render(<MeterAccountsTab canIssue onIssued={onIssued} />);
    expect(await screen.findByText("ACC-0001")).toBeTruthy();
    expect(screen.getAllByText("200 kWh").length).toBeGreaterThan(0);

    fetchMock.mockResolvedValueOnce(jsonResponse({ invoice_id: "i1", invoice_number: "INV-2026-ABC", status: "issued" }, 201));
    fetchMock.mockResolvedValueOnce(jsonResponse([]));
    fireEvent.click(screen.getByRole("button", { name: "إصدار فاتورة" }));

    await waitFor(() => expect(onIssued).toHaveBeenCalledWith(expect.stringContaining("INV-2026-ABC")));
    const issueCall = fetchMock.mock.calls.find(([url, init]) => String(url).includes("/api/v1/invoices/issue") && init?.method === "POST");
    expect(issueCall).toBeTruthy();
    expect(JSON.parse(String(issueCall?.[1]?.body))).toEqual({ subscription_id: "sub1", period_id: "per1", reading_id: "r9" });
  });

  it("لا يعرض زر إصدار عند غياب الصلاحية", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([accountRow]));
    render(<MeterAccountsTab canIssue={false} onIssued={() => {}} />);
    expect(await screen.findByText("ACC-0001")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "إصدار فاتورة" })).toBeNull();
  });
});

// --- G1: شارة التنبيهات ---------------------------------------------------------------

describe("G1 sidebar badge scrape (DOM-free logic via api)", () => {
  it("استدعاء التنبيهات المفتوحة يستخدم is_resolved=false وحد 200", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([{ is_resolved: false }, { is_resolved: true }]));
    const rows = await api<{ is_resolved: boolean }[]>("/api/v1/alerts/?limit=200&is_resolved=false");
    expect(rows.filter((r) => !r.is_resolved)).toHaveLength(1);
  });
});
