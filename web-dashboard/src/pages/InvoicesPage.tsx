// شاشة الفوترة (4-C): إصدار من قراءة بمعاينة وتأكيد، قائمة بفلاتر، تفاصيل، وإلغاء بسبب إلزامي.
import { Alert, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useEffect, useMemo, useState } from "react";
import { useAuth } from "../auth";
import { InvoiceBreakdown, type InvoiceLike } from "../components/InvoiceBreakdown";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { INVOICE_STATUS, fmtAmount, fmtDateAden, fmtRiyal } from "../lib/day4";
import { i18nText } from "../i18n";
import { mapServerError } from "../lib/errors";
import { calcBill, type SlabInput } from "../lib/tariffCalc";
import { useResourceList } from "../lib/useResourceList";
import { downloadCsv } from "../lib/csv";
import { colors } from "../design/tokens";
import { MeterAccountsTab } from "../components/MeterAccountsTab";
import { ACCOUNT_TABS, type AccountTab } from "../lib/meterAccounts";

interface Invoice extends InvoiceLike {
  invoice_id: string; invoice_number: string; barcode: string; subscription_id: string; period_id: string; reading_id: string;
  tariff_id: string; due_date: string; status: string | null; void_reason: string | null; issue_date: string | null;
}
interface Sub { subscription_id: string; account_number: string; subscriber_id: string; tariff_id: string; phase_type: string | null }
interface Subscriber { subscriber_id: string; full_name: string; subscriber_code: string }
interface Period { period_id: string; period_code: string }
interface Reading { reading_id: string; meter_id: string; period_id: string; consumed_kwh: string; current_reading_kwh: string; previous_reading_kwh: string }
interface Meter { meter_id: string; meter_serial: string; subscription_id: string | null }
interface Balance { total_amount: string; paid_amount: string; remaining: string; status: string | null }
interface BatchSkip { subscriber_id: string | null; reason: string }
interface BatchResult { issued_count: number; skipped: BatchSkip[]; errors: BatchSkip[] }
function batchReasonLabel(reason: string): string {
  if (reason === "no_reading_in_period") return "لا توجد قراءة في هذه الفترة";
  if (reason === "already_invoiced") return "فاتورة موجودة لهذه القراءة";
  return reason;
}
interface Tariff { fixed_fee_1phase: string; fixed_fee_3phase: string; other_fixed_fees: string | null }

export default function InvoicesPage() {
  const { me } = useAuth();
  const canIssue = hasPermission(me, "invoices.issue");
  const canVoid = hasPermission(me, "invoices.void");
  const [status, setStatus] = useState(""); const [periodF, setPeriodF] = useState(""); const [subscriberF, setSubscriberF] = useState("");
  const [tab, setTab] = useState<AccountTab>("invoices"); // G4: تبويب حسابات العدادات
  const invoices = useResourceList<Invoice>("/api/v1/invoices/?limit=200");
  const subs = useResourceList<Sub>("/api/v1/subscriptions/?limit=200");
  const subscribers = useResourceList<Subscriber>("/api/v1/subscribers/?limit=200");
  const periods = useResourceList<Period>("/api/v1/billing-periods/?limit=200");
  const readings = useResourceList<Reading>("/api/v1/readings/?limit=200");
  const meters = useResourceList<Meter>("/api/v1/meters/?limit=200");
  const [notice, setNotice] = useState<Notice | null>(null);

  const subMap = useMemo(() => Object.fromEntries(subs.rows.map((s) => [s.subscription_id, s])), [subs.rows]);
  const subscriberName = useMemo(() => Object.fromEntries(subscribers.rows.map((s) => [s.subscriber_id, s.full_name])), [subscribers.rows]);
  const periodCode = useMemo(() => Object.fromEntries(periods.rows.map((p) => [p.period_id, p.period_code])), [periods.rows]);
  const filtered = invoices.rows.filter((i) =>
    (!status || i.status === status) && (!periodF || i.period_id === periodF) &&
    (!subscriberF || subMap[i.subscription_id]?.subscriber_id === subscriberF));
  const invoiceValue = filtered.reduce((sum, invoice) => sum + (Number(invoice.total_amount) || 0), 0);
  const issuedCount = filtered.filter((invoice) => invoice.status === "issued").length;
  const paidCount = filtered.filter((invoice) => invoice.status === "paid").length;
  const overdueCount = filtered.filter((invoice) => invoice.status === "overdue").length;
  const partialCount = filtered.filter((invoice) => invoice.status === "partially_paid").length;

  // إصدار
  const [issueOpen, setIssueOpen] = useState(false);
  const [subId, setSubId] = useState(""); const [perId, setPerId] = useState(""); const [readId, setReadId] = useState("");
  const [tariffSlabs, setTariffSlabs] = useState<SlabInput[]>([]); const [tariff, setTariff] = useState<Tariff | null>(null);
  const [issueErr, setIssueErr] = useState(""); const [busy, setBusy] = useState(false);
  const invoicedReadings = new Set(invoices.rows.filter((i) => i.status !== "void").map((i) => i.reading_id));
  const subMeters = meters.rows.filter((m) => m.subscription_id === subId).map((m) => m.meter_id);
  const readingOptions = readings.rows.filter((r) => subMeters.includes(r.meter_id) && (!perId || r.period_id === perId) && !invoicedReadings.has(r.reading_id));
  const reading = readings.rows.find((r) => r.reading_id === readId);
  useEffect(() => {
    const s = subMap[subId];
    if (!s) { setTariffSlabs([]); setTariff(null); return; }
    void api<SlabInput[]>(`/api/v1/tariffs/${s.tariff_id}/slabs`).then((x) => setTariffSlabs([...x].sort((a, b) => Number(a.from_kwh) - Number(b.from_kwh)))).catch(() => setTariffSlabs([]));
    void api<Tariff>(`/api/v1/tariffs/${s.tariff_id}`).then(setTariff).catch(() => setTariff(null));
  }, [subId, subMap]);
  const previewCalc = reading && tariff ? (() => {
    const e = calcBill(tariffSlabs, Number(reading.consumed_kwh));
    const three = (subMap[subId]?.phase_type ?? "").includes("3");
    const fixed = Number(three ? tariff.fixed_fee_3phase : tariff.fixed_fee_1phase) + Number(tariff.other_fixed_fees ?? 0);
    return { ...e, fixed, total: e.energy + fixed };
  })() : null;

  async function issue() {
    setBusy(true); setIssueErr("");
    try {
      const inv = await api<Invoice>("/api/v1/invoices/issue", { method: "POST", body: JSON.stringify({ subscription_id: subId, period_id: perId, reading_id: readId }) });
      setIssueOpen(false); invoices.reload(); setDetail(inv);
      setNotice({ message: i18nText("صدرت الفاتورة") + " " + inv.invoice_number, severity: "success" });
      if (previewCalc && Math.abs(previewCalc.total - Number(inv.total_amount)) > 0.001)
        setNotice({ message: i18nText("تنبيه: إجمالي الخادم يختلف عن المعاينة، المعتمد هو الخادم"), severity: "info" });
    } catch (e) {
      setIssueErr(i18nText(mapServerError(e, { conflictMessage: "رُفض الإصدار: توجد فاتورة لهذه القراءة، أو القراءة ليست ضمن الفترة المختارة" }).formMessage));
    } finally { setBusy(false); }
  }

  // إصدار جماعي (M3)
  const [batchOpen, setBatchOpen] = useState(false);
  const [batchPeriod, setBatchPeriod] = useState("");
  const [batchResult, setBatchResult] = useState<BatchResult | null>(null);
  const [batchErr, setBatchErr] = useState("");
  async function runBatch() {
    setBusy(true); setBatchErr("");
    try {
      const res = await api<BatchResult>("/api/v1/invoices/issue-batch", { method: "POST", body: JSON.stringify({ period_id: batchPeriod }) });
      setBatchResult(res); invoices.reload();
      setNotice({ message: i18nText("أُصدرت الفواتير الجماعية"), severity: "success" });
    } catch (e) {
      setBatchErr(i18nText(mapServerError(e, { conflictMessage: "فشل الإصدار الجماعي: تحقّق من الفترة ثم حاول مرة أخرى" }).formMessage));
    } finally { setBusy(false); }
  }

  // تفاصيل وإلغاء
  const [detail, setDetail] = useState<Invoice | null>(null);
  const [balance, setBalance] = useState<Balance | null>(null);
  const [voidOpen, setVoidOpen] = useState(false); const [reason, setReason] = useState(""); const [voidErr, setVoidErr] = useState("");
  useEffect(() => {
    setBalance(null);
    if (detail) void api<Balance>(`/api/v1/payments/invoice/${detail.invoice_id}/balance`).then(setBalance).catch(() => setBalance(null));
  }, [detail]);
  async function doVoid() {
    if (!detail) return;
    setBusy(true); setVoidErr("");
    try {
      const inv = await api<Invoice>(`/api/v1/invoices/${detail.invoice_id}/void`, { method: "POST", body: JSON.stringify({ void_reason: reason }) });
      setDetail(inv); setVoidOpen(false); setReason(""); invoices.reload();
      setNotice({ message: i18nText("أُلغيت الفاتورة"), severity: "success" });
    } catch (e) {
      setVoidErr(i18nText(mapServerError(e, { conflictMessage: "لا يمكن إلغاء فاتورة مدفوعة كليًا أو جزئيًا أو ملغاة سابقًا" }).formMessage));
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="page-heading">
        <div><h1>{i18nText("إدارة الفواتير")}</h1><div className="page-subtitle">{i18nText("إصدار ومراجعة الفواتير المحسوبة من قراءات الاستهلاك، مع الاحتفاظ بسجل الإلغاء.")}</div></div>
        <div className="page-actions">
          <Button variant="outlined" onClick={() => downloadCsv("invoices.csv", ["رقم الفاتورة","المشترك","الفترة","kWh","الإجمالي","الاستحقاق","الحالة"], filtered.map((r) => [r.invoice_number, subscriberName[subMap[r.subscription_id]?.subscriber_id], periodCode[r.period_id], r.consumed_kwh, r.total_amount, r.due_date, r.status]))}>{i18nText("تصدير CSV")}</Button>
          {canIssue && <Button variant="contained" onClick={() => { setSubId(""); setPerId(""); setReadId(""); setIssueErr(""); setIssueOpen(true); }}>{i18nText("إصدار فاتورة")}</Button>}
          {canIssue && <Button variant="outlined" onClick={() => { setBatchPeriod(""); setBatchResult(null); setBatchErr(""); setBatchOpen(true); }}>{i18nText("إصدار جماعي")}</Button>}
        </div>
      </div>
      <div className="account-tabs" role="tablist">
        {ACCOUNT_TABS.map((item) => (
          <button key={item.value} role="tab" aria-selected={tab === item.value}
            className={"account-tab" + (tab === item.value ? " active" : "")}
            onClick={() => setTab(item.value)}>{i18nText(item.label)}</button>
        ))}
      </div>
      {tab === "meter-accounts" ? (
        <MeterAccountsTab canIssue={canIssue} onIssued={(message) => { setNotice({ message, severity: "success" }); invoices.reload(); }} />
      ) : (
      <>
      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("قيمة الفواتير المعروضة")}</span><strong>{fmtRiyal(invoiceValue)}</strong><span className="module-metric-note">{i18nText("إجمالي السجلات بعد الفلترة")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("إجمالي الفواتير")}</span><strong>{filtered.length}</strong><span className="module-metric-note">{i18nText("فاتورة ضمن القائمة")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("صادرة / مدفوعة جزئيًا")}</span><strong>{issuedCount + partialCount}</strong><span className="module-metric-note">{issuedCount} صادرة · {partialCount} جزئية</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("مدفوعة / متأخرة")}</span><strong>{paidCount} / {overdueCount}</strong><span className="module-metric-note">{i18nText("حالة التحصيل في السجلات المعروضة")}</span></article>
      </div>
      <div className="module-filters flex gap-2 mb-3">
        <TextField select size="small" label={i18nText("الحالة")} value={status} onChange={(e) => setStatus(e.target.value)} sx={{ minWidth: 160 }}>
          <MenuItem value="">{i18nText("الكل")}</MenuItem>{Object.entries(INVOICE_STATUS).map(([k, v]) => <MenuItem key={k} value={k}>{v}</MenuItem>)}
        </TextField>
        <TextField select size="small" label={i18nText("الفترة")} value={periodF} onChange={(e) => setPeriodF(e.target.value)} sx={{ minWidth: 160 }}>
          <MenuItem value="">{i18nText("الكل")}</MenuItem>{periods.rows.map((p) => <MenuItem key={p.period_id} value={p.period_id}>{p.period_code}</MenuItem>)}
        </TextField>
        <TextField select size="small" label={i18nText("المشترك")} value={subscriberF} onChange={(e) => setSubscriberF(e.target.value)} sx={{ minWidth: 200 }}>
          <MenuItem value="">{i18nText("الكل")}</MenuItem>{subscribers.rows.map((p) => <MenuItem key={p.subscriber_id} value={p.subscriber_id}>{p.full_name}</MenuItem>)}
        </TextField>
      </div>
      {invoices.error && <Alert severity="error" sx={{ mb: 2 }}>{invoices.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow><TableCell>{i18nText("رقم الفاتورة")}</TableCell><TableCell>{i18nText("المشترك")}</TableCell><TableCell>{i18nText("الفترة")}</TableCell><TableCell>kWh</TableCell><TableCell>{i18nText("الإجمالي")}</TableCell><TableCell>{i18nText("الاستحقاق")}</TableCell><TableCell>{i18nText("الحالة")}</TableCell><TableCell>{i18nText("إجراءات")}</TableCell></TableRow></TableHead>
          <TableBody>
            {filtered.map((i) => (
              <TableRow key={i.invoice_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{i.invoice_number}</TableCell>
                <TableCell>{subscriberName[subMap[i.subscription_id]?.subscriber_id] ?? "-"}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{periodCode[i.period_id] ?? "-"}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(i.consumed_kwh)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(i.total_amount)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtDateAden(i.due_date)}</TableCell>
                <TableCell><Chip size="small" color={i.status === "paid" ? "success" : i.status === "void" ? "default" : i.status === "partially_paid" ? "warning" : i.status === "overdue" ? "error" : "info"} label={i18nText(INVOICE_STATUS[i.status ?? ""] ?? i.status ?? "-")} /></TableCell>
                <TableCell><Button size="small" onClick={() => setDetail(i)}>{i18nText("تفاصيل")}</Button></TableCell>
              </TableRow>
            ))}
            {!invoices.loading && filtered.length === 0 && <TableRow><TableCell colSpan={8}>{i18nText("لا توجد فواتير")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>

      </>
      )}

      <Dialog open={issueOpen} onClose={() => !busy && setIssueOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{i18nText("إصدار فاتورة من قراءة")}</DialogTitle>
        <DialogContent>
          {issueErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{issueErr}</div>}
          <TextField select fullWidth margin="dense" label={i18nText("الاشتراك")} required value={subId} onChange={(e) => { setSubId(e.target.value); setReadId(""); }}>
            {subs.rows.map((s) => <MenuItem key={s.subscription_id} value={s.subscription_id}>{s.account_number} - {subscriberName[s.subscriber_id] ?? ""}</MenuItem>)}
          </TextField>
          <TextField select fullWidth margin="dense" label={i18nText("الفترة")} required value={perId} onChange={(e) => { setPerId(e.target.value); setReadId(""); }}>
            {periods.rows.map((p) => <MenuItem key={p.period_id} value={p.period_id}>{p.period_code}</MenuItem>)}
          </TextField>
          <TextField select fullWidth margin="dense" label={i18nText("القراءة (غير المفوترة)")} required value={readId} onChange={(e) => setReadId(e.target.value)} disabled={!subId || !perId}
            helperText={subId && perId && readingOptions.length === 0 ? i18nText("لا توجد قراءة غير مفوترة لهذا الاشتراك في هذه الفترة") : undefined}>
            {readingOptions.map((r) => <MenuItem key={r.reading_id} value={r.reading_id}><span dir="ltr">{fmtAmount(r.previous_reading_kwh)} → {fmtAmount(r.current_reading_kwh)} = {fmtAmount(r.consumed_kwh)} kWh</span></MenuItem>)}
          </TextField>
          {previewCalc && (
            <Alert severity="info" sx={{ mt: 1 }}>
              <div>{i18nText("معاينة (تقديرية، الخادم هو المرجع):")}</div>
              {previewCalc.lines.map((l, i) => <div key={i} dir="ltr">{l.kwh} kWh × {l.price} = {fmtAmount(l.amount)}</div>)}
              <div dir="ltr">{i18nText("رسم ثابت")} {fmtAmount(previewCalc.fixed)}</div>
              <b dir="ltr">{i18nText("الإجمالي المتوقع:")} {fmtRiyal(previewCalc.total)}</b>
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setIssueOpen(false)} disabled={busy}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" disabled={busy || !readId} onClick={() => void issue()}>{i18nText("تأكيد الإصدار")}</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={batchOpen} onClose={() => !busy && setBatchOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{i18nText("إصدار جماعي للفترة")}</DialogTitle>
        <DialogContent>
          {batchErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{batchErr}</div>}
          {!batchResult && (
            <>
              <Typography variant="body2" sx={{ mb: 1 }}>
                {i18nText("اختر الفترة الفوترة لإصدار فاتورة واحدة لكل اشتراك لديه قراءة فيها. القراءات المفوترة تُتخطى تلقائيًا.")}
              </Typography>
              <TextField select fullWidth margin="dense" label={i18nText("الفترة")} required value={batchPeriod} onChange={(e) => setBatchPeriod(e.target.value)}>
                {periods.rows.map((p) => <MenuItem key={p.period_id} value={p.period_id}>{p.period_code}</MenuItem>)}
              </TextField>
            </>
          )}
          {batchResult && (
            <Alert severity={batchResult.errors.length > 0 ? "warning" : "success"} sx={{ mt: 1 }}>
              <div><b>{i18nText("صدرت فواتير:")}</b> {batchResult.issued_count}</div>
              <div><b>{i18nText("مُتخطاة:")}</b> {batchResult.skipped.length}</div>
              {batchResult.skipped.map((s, idx) => (
                <Typography key={`s${idx}`} variant="body2">• {s.subscriber_id ? subscriberName[s.subscriber_id] ?? "-" : "-"}: {i18nText(batchReasonLabel(s.reason))}</Typography>
              ))}
              <div><b>{i18nText("أخطاء:")}</b> {batchResult.errors.length}</div>
              {batchResult.errors.map((s, idx) => (
                <Typography key={`e${idx}`} variant="body2">• {s.subscriber_id ? subscriberName[s.subscriber_id] ?? "-" : "-"}: {s.reason}</Typography>
              ))}
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setBatchOpen(false)} disabled={busy}>{batchResult ? i18nText("إغلاق") : i18nText("إلغاء")}</Button>
          {!batchResult && <Button variant="contained" disabled={busy || !batchPeriod} onClick={() => void runBatch()}>{i18nText("تنفيذ الإصدار")}</Button>}
        </DialogActions>
      </Dialog>

      <Dialog open={!!detail} onClose={() => setDetail(null)} fullWidth maxWidth="md">
        {detail && (<>
          <DialogTitle>{i18nText("فاتورة")} <span dir="ltr">{detail.invoice_number}</span> <Chip size="small" label={i18nText(INVOICE_STATUS[detail.status ?? ""] ?? detail.status ?? "-")} /></DialogTitle>
          <DialogContent>
            <Typography>المشترك: {subscriberName[subMap[detail.subscription_id]?.subscriber_id] ?? "-"} | الاشتراك: <span dir="ltr">{subMap[detail.subscription_id]?.account_number}</span> {i18nText("| الفترة:")} <span dir="ltr">{periodCode[detail.period_id]}</span></Typography>
            <Typography sx={{ mb: 1 }}>{i18nText("الاستهلاك:")} <span dir="ltr">{fmtAmount(detail.consumed_kwh)} kWh</span> {i18nText("| الاستحقاق:")} <span dir="ltr">{fmtDateAden(detail.due_date)}</span> {i18nText("| الباركود:")} <span dir="ltr">{detail.barcode}</span></Typography>
            <InvoiceBreakdown inv={detail} />
            {balance && <Alert severity="info" sx={{ mt: 1 }}><span dir="ltr">{i18nText("المدفوع")} {fmtRiyal(balance.paid_amount)} | {i18nText("المتبقي")} {fmtRiyal(balance.remaining)}</span></Alert>}
            {detail.void_reason && <Alert severity="warning" sx={{ mt: 1 }}>{i18nText("سبب الإلغاء:")} {i18nText(detail.void_reason)}</Alert>}
          </DialogContent>
          <DialogActions>
            <Button onClick={() => window.open(`/print/invoice/${detail.invoice_id}`, "_blank")}>{i18nText("طباعة")}</Button>
            {canVoid && detail.status !== "void" && <Button color="error" onClick={() => { setVoidErr(""); setVoidOpen(true); }}>{i18nText("إلغاء الفاتورة")}</Button>}
            <Button onClick={() => setDetail(null)}>{i18nText("إغلاق")}</Button>
          </DialogActions>
        </>)}
      </Dialog>

      <Dialog open={voidOpen} onClose={() => !busy && setVoidOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{i18nText("إلغاء الفاتورة")}</DialogTitle>
        <DialogContent>
          {voidErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{voidErr}</div>}
          <TextField fullWidth margin="dense" label={i18nText("سبب الإلغاء (إلزامي)")} required value={reason} onChange={(e) => setReason(e.target.value)} />
          <Typography variant="body2">{i18nText("الإلغاء لا يحذف السجل؛ يبقى ظاهرًا بحالة ملغاة.")}</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setVoidOpen(false)} disabled={busy}>{i18nText("رجوع")}</Button>
          <Button color="error" variant="contained" disabled={busy || !reason.trim()} onClick={() => void doVoid()}>{i18nText("تأكيد الإلغاء")}</Button>
        </DialogActions>
      </Dialog>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
