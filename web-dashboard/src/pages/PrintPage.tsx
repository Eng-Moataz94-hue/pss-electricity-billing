import { i18nText } from "../i18n";
// عرض الطباعة (4-E): فاتورة وسند قبض. @media print في index.css؛ بلا مكتبة جديدة.
import { Button, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { InvoiceBreakdown, type InvoiceLike } from "../components/InvoiceBreakdown";
import { api } from "../lib/api";
import { INVOICE_STATUS, fmtDateAden, fmtDateTimeAden, fmtRiyal } from "../lib/day4";

interface Inv extends InvoiceLike { invoice_id: string; invoice_number: string; barcode: string; subscription_id: string; period_id: string; reading_id: string; due_date: string; issue_date: string | null; status: string | null }
interface Pay { payment_id: string; receipt_number: string; amount_paid: string; overpayment_credit: string | null; paid_at: string | null; invoice_id: string | null; allocated_amount: string | null; sender_name: string | null; tamper_chain_hash: string }
interface Sub { subscriber_id: string; account_number: string; phase_type: string | null }
interface Subscriber { full_name: string; subscriber_code: string; primary_mobile: string }
interface Meter { meter_serial: string; ct_ratio: string; subscription_id: string | null }
interface Period { period_id: string; period_code: string }

function Header({ title }: { title: string }) {
  return (
    <div style={{ borderBottom: "2px solid #000", marginBottom: 12, paddingBottom: 8 }}>
      <Typography variant="h5">{i18nText("شركة الكهرباء - فرع إب (PSS)")}</Typography>
      <Typography variant="h6">{title}</Typography>
    </div>
  );
}

export default function PrintPage({ kind, id }: { kind: "invoice" | "receipt"; id: string }) {
  const [inv, setInv] = useState<Inv | null>(null);
  const [pay, setPay] = useState<Pay | null>(null);
  const [sub, setSub] = useState<Sub | null>(null);
  const [subscriber, setSubscriber] = useState<Subscriber | null>(null);
  const [meter, setMeter] = useState<Meter | null>(null);
  const [period, setPeriod] = useState<Period | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    (async () => {
      try {
        let invoice: Inv;
        if (kind === "invoice") { invoice = await api<Inv>(`/api/v1/invoices/${id}`); setInv(invoice); }
        else {
          const all = await api<Pay[]>("/api/v1/payments/?limit=200");
          const p = all.find((x) => x.payment_id === id);
          if (!p || !p.invoice_id) throw new Error("السند غير موجود");
          setPay(p); invoice = await api<Inv>(`/api/v1/invoices/${p.invoice_id}`); setInv(invoice);
        }
        const s = await api<Sub>(`/api/v1/subscriptions/${invoice.subscription_id}`); setSub(s);
        setSubscriber(await api<Subscriber>(`/api/v1/subscribers/${s.subscriber_id}`));
        const ms = await api<Meter[]>("/api/v1/meters/?limit=200");
        setMeter(ms.find((m) => m.subscription_id === invoice.subscription_id) ?? null);
        const ps = await api<Period[]>("/api/v1/billing-periods/?limit=200");
        setPeriod(ps.find((p) => p.period_id === invoice.period_id) ?? null);
      } catch (e) { setErr(e instanceof Error ? e.message : "تعذر التحميل"); }
    })();
  }, [kind, id]);

  if (err) return <Typography sx={{ p: 4 }} color="error">{err}</Typography>;
  if (!inv) return <Typography sx={{ p: 4 }}>{i18nText("جارٍ التحميل...")}</Typography>;
  const field = (l: string, v: string | undefined | null) => <div><b>{l}:</b> <span dir="ltr" style={{ fontVariantNumeric: "tabular-nums" }}>{v ?? "-"}</span></div>;
  return (
    <div className="print-sheet" dir="rtl" style={{ maxWidth: 800, margin: "0 auto", padding: 24 }}>
      <div className="no-print" style={{ marginBottom: 12 }}><Button variant="contained" onClick={() => window.print()}>{i18nText("طباعة / حفظ PDF")}</Button></div>
      <Header title={kind === "invoice" ? "فاتورة استهلاك كهرباء" : "سند قبض نقدي"} />
      {kind === "invoice" ? (<>
        {field("رقم الفاتورة", inv.invoice_number)}
        {field("الفترة", period?.period_code)}
        {field("تاريخ الإصدار (عدن)", fmtDateAden(inv.issue_date))}
        {field("تاريخ الاستحقاق", fmtDateAden(inv.due_date))}
        {field("الحالة", INVOICE_STATUS[inv.status ?? ""] ?? inv.status)}
      </>) : (<>
        {field("رقم السند", pay?.receipt_number)}
        {field("التاريخ (عدن)", fmtDateTimeAden(pay?.paid_at))}
        {field("الفاتورة", inv.invoice_number)}
        {field("طريقة الدفع", "نقدي")}
      </>)}
      <hr />
      <div><b>{i18nText("المشترك:")}</b> {subscriber?.full_name} <span dir="ltr">({subscriber?.subscriber_code})</span></div>
      {field("رقم الاشتراك", sub?.account_number)}
      {field("العداد", meter?.meter_serial)}
      {field("نسبة CT", meter?.ct_ratio)}
      {field("الاستهلاك kWh", inv.consumed_kwh)}
      <hr />
      {kind === "invoice" ? <InvoiceBreakdown inv={inv} /> : (<>
        <Typography variant="h6">{i18nText("المبلغ المستلم:")} <span dir="ltr">{fmtRiyal(pay?.amount_paid)}</span></Typography>
        {pay?.allocated_amount && <div>{i18nText("المخصَّص للفاتورة:")} <span dir="ltr">{fmtRiyal(pay.allocated_amount)}</span></div>}
        {pay?.overpayment_credit && <div>{i18nText("رصيد زائد:")} <span dir="ltr">{fmtRiyal(pay.overpayment_credit)}</span></div>}
        <div>{i18nText("إجمالي الفاتورة:")} <span dir="ltr">{fmtRiyal(inv.total_amount)}</span></div>
        {pay?.sender_name && <div>الدافع: {pay.sender_name}</div>}
        <div dir="ltr" style={{ fontSize: 11, wordBreak: "break-all" }}>chain: {pay?.tamper_chain_hash}</div>
      </>)}
      <hr />
      <div dir="ltr" style={{ fontFamily: "monospace", fontSize: 18, letterSpacing: 2, textAlign: "center" }}>*{inv.barcode}*</div>
      <div style={{ marginTop: 32, display: "flex", justifyContent: "space-between" }}><span>{i18nText("توقيع المحاسب: ____________")}</span><span>{i18nText("ختم الشركة")}</span></div>
    </div>
  );
}
