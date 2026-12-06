import { i18nText } from "../i18n";
// شاشة المدفوعات النقدية (4-D): الرصيد قبل الدفع، نتيجة الخادم بعده، وسلسلة التدقيق.
import { Alert, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useEffect, useMemo, useState } from "react";
import { useAuth } from "../auth";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { INVOICE_STATUS, fmtDateTimeAden, fmtRiyal, shortHash, sumDecimalStrings } from "../lib/day4";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";
import { downloadCsv } from "../lib/csv";
import { colors } from "../design/tokens";

interface Payment {
  payment_id: string; receipt_number: string; amount_paid: string; overpayment_credit: string | null; payment_method: string;
  sender_name: string | null; tamper_chain_hash: string; paid_at: string | null; invoice_id: string | null; allocated_amount: string | null;
}
interface Invoice { invoice_id: string; invoice_number: string; status: string | null; total_amount: string }
interface Balance { total_amount: string; paid_amount: string; remaining: string; status: string | null }

export default function PaymentsPage() {
  const { me } = useAuth();
  const canRecord = hasPermission(me, "payments.record");
  const payments = useResourceList<Payment>("/api/v1/payments/?limit=200");
  const invoices = useResourceList<Invoice>("/api/v1/invoices/?limit=200");
  const invNumber = useMemo(() => Object.fromEntries(invoices.rows.map((i) => [i.invoice_id, i.invoice_number])), [invoices.rows]);
  const payable = invoices.rows.filter((i) => ["issued", "partially_paid", "overdue"].includes(i.status ?? ""));
  const collectedTotal = sumDecimalStrings(payments.rows.map((payment) => payment.amount_paid));
  const overpaymentTotal = sumDecimalStrings(payments.rows.map((payment) => payment.overpayment_credit));
  const allocatedTotal = sumDecimalStrings(payments.rows.map((payment) => payment.allocated_amount));
  const [open, setOpen] = useState(false);
  const [invId, setInvId] = useState(""); const [amount, setAmount] = useState(""); const [sender, setSender] = useState("");
  const [balance, setBalance] = useState<Balance | null>(null);
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ p: Payment; after: Balance | null } | null>(null);
  const [detail, setDetail] = useState<Payment | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);

  useEffect(() => {
    setBalance(null);
    if (invId) void api<Balance>(`/api/v1/payments/invoice/${invId}/balance`).then(setBalance).catch(() => setBalance(null));
  }, [invId]);

  async function save() {
    setBusy(true); setErr("");
    try {
      const body: Record<string, unknown> = { invoice_id: invId, amount_paid: amount };
      if (sender.trim()) body.sender_name = sender.trim();
      const p = await api<Payment>("/api/v1/payments/cash", { method: "POST", body: JSON.stringify(body) });
      const after = await api<Balance>(`/api/v1/payments/invoice/${invId}/balance`).catch(() => null);
      setResult({ p, after }); payments.reload(); invoices.reload();
      setNotice({ message: i18nText("سُجّل السند") + " " + p.receipt_number, severity: "success" });
    } catch (e) {
      setErr(i18nText(mapServerError(e, { conflictMessage: "لا يمكن الدفع: الفاتورة ملغاة أو مسدّدة بالكامل" }).formMessage));
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="page-heading">
        <div><h1>{i18nText("التحصيل والمدفوعات")}</h1><div className="page-subtitle">{i18nText("متابعة الدفعات النقدية، تخصيصها للفواتير، وأرقام الإيصالات الصادرة.")}</div></div>
        <div className="page-actions">
          <Button variant="outlined" onClick={() => downloadCsv("payments.csv", ["رقم السند","الفاتورة","المبلغ","المخصص","رصيد زائد","التاريخ"], payments.rows.map((r) => [r.receipt_number, r.invoice_id ? invNumber[r.invoice_id] : "", r.amount_paid, r.allocated_amount, r.overpayment_credit, r.paid_at]))}>{i18nText("تصدير CSV")}</Button>
          {canRecord && <Button variant="contained" onClick={() => { setInvId(""); setAmount(""); setSender(""); setErr(""); setResult(null); setOpen(true); }}>{i18nText("تسجيل دفعة نقدية")}</Button>}
        </div>
      </div>
      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("إجمالي المبالغ المستلمة")}</span><strong>{fmtRiyal(collectedTotal)}</strong><span className="module-metric-note">{i18nText("ضمن الدفعات المحمّلة")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("عدد سندات القبض")}</span><strong>{payments.rows.length}</strong><span className="module-metric-note">{i18nText("سندًا مسجلًا")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("المخصص للفواتير")}</span><strong>{fmtRiyal(allocatedTotal)}</strong><span className="module-metric-note">{i18nText("مبالغ مرتبطة بالفواتير")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("أرصدة زائدة")}</span><strong>{fmtRiyal(overpaymentTotal)}</strong><span className="module-metric-note">{i18nText("تحتاج متابعة محاسبية")}</span></article>
      </div>
      {payments.error && <Alert severity="error" sx={{ mb: 2 }}>{payments.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small" sx={{ minWidth: 1060 }}>
          <TableHead><TableRow><TableCell>{i18nText("رقم السند")}</TableCell><TableCell>{i18nText("الفاتورة")}</TableCell><TableCell>{i18nText("المبلغ")}</TableCell><TableCell>{i18nText("المخصَّص للفاتورة")}</TableCell><TableCell>{i18nText("رصيد زائد")}</TableCell><TableCell>{i18nText("الطريقة")}</TableCell><TableCell>{i18nText("التاريخ (عدن)")}</TableCell><TableCell>{i18nText("إجراءات")}</TableCell></TableRow></TableHead>
          <TableBody>
            {payments.rows.map((p) => (
              <TableRow key={p.payment_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{p.receipt_number}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{p.invoice_id ? invNumber[p.invoice_id] ?? "-" : "-"}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(p.amount_paid)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(p.allocated_amount)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{p.overpayment_credit ? fmtRiyal(p.overpayment_credit) : "-"}</TableCell>
                <TableCell>{i18nText(p.payment_method === "cash" ? "نقدي" : p.payment_method)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtDateTimeAden(p.paid_at)}</TableCell>
                <TableCell sx={{ minWidth: 104 }}><Button size="small" onClick={() => setDetail(p)}>{i18nText("تفاصيل")}</Button></TableCell>
              </TableRow>
            ))}
            {!payments.loading && payments.rows.length === 0 && <TableRow><TableCell colSpan={8}>{i18nText("لا توجد مدفوعات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={open} onClose={() => !busy && setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{i18nText("تسجيل دفعة نقدية")}</DialogTitle>
        <DialogContent>
          {err && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{err}</div>}
          {!result && (<>
            <TextField select fullWidth margin="dense" label={i18nText("الفاتورة (غير المسددة)")} required value={invId} onChange={(e) => setInvId(e.target.value)}>
              {payable.map((i) => <MenuItem key={i.invoice_id} value={i.invoice_id}>{i.invoice_number} - {fmtRiyal(i.total_amount)} ({i18nText(INVOICE_STATUS[i.status ?? ""] ?? i.status ?? "-")})</MenuItem>)}
            </TextField>
            {balance && <Alert severity="info" sx={{ my: 1 }}><span dir="ltr">{i18nText("الإجمالي")} {fmtRiyal(balance.total_amount)} | {i18nText("المدفوع")} {fmtRiyal(balance.paid_amount)} | <b>{i18nText("المتبقي")} {fmtRiyal(balance.remaining)}</b></span></Alert>}
            <TextField fullWidth margin="dense" label={i18nText("المبلغ (ريال)")} required value={amount} onChange={(e) => setAmount(e.target.value)} inputProps={{ inputMode: "decimal", dir: "ltr", style: { textAlign: "left" } }} />
            <TextField fullWidth margin="dense" label={i18nText("طريقة الدفع")} value={i18nText("نقدي")} disabled />
            <TextField fullWidth margin="dense" label={i18nText("اسم الدافع / ملاحظة")} value={sender} onChange={(e) => setSender(e.target.value)} />
            {balance && amount && /^\d+(\.\d+)?$/.test(amount) && Number(amount) > Number(balance.remaining) &&
              <Alert severity="warning" sx={{ mt: 1 }}>{i18nText("المبلغ أكبر من المتبقي؛ الزيادة تُسجَّل رصيدًا زائدًا (overpayment_credit).")}</Alert>}
          </>)}
          {result && (
            <div>
              <Alert severity="success" sx={{ mb: 1 }}>{i18nText("سُجّلت الدفعة")}</Alert>
              <Typography dir="ltr">{i18nText("رقم السند:")} <b>{result.p.receipt_number}</b></Typography>
              {result.after && <Typography>{i18nText("حالة الفاتورة الآن:")} <b>{i18nText(INVOICE_STATUS[result.after.status ?? ""] ?? result.after.status ?? "-")}</b> {i18nText("| المتبقي:")} <span dir="ltr">{fmtRiyal(result.after.remaining)}</span></Typography>}
              {result.p.overpayment_credit && <Typography>{i18nText("رصيد زائد:")} <span dir="ltr">{fmtRiyal(result.p.overpayment_credit)}</span></Typography>}
              <Typography dir="ltr" variant="body2">chain: {shortHash(result.p.tamper_chain_hash)}</Typography>
            </div>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)} disabled={busy}>{i18nText(result ? "إغلاق" : "إلغاء")}</Button>
          {result && <Button onClick={() => window.open(`/print/receipt/${result.p.payment_id}`, "_blank")}>{i18nText("طباعة السند")}</Button>}
          {!result && <Button variant="contained" disabled={busy || !invId || !amount} onClick={() => void save()}>{i18nText("تسجيل")}</Button>}
        </DialogActions>
      </Dialog>

      <Dialog open={!!detail} onClose={() => setDetail(null)} fullWidth maxWidth="sm">
        {detail && (<>
          <DialogTitle>{i18nText("سند")} <span dir="ltr">{detail.receipt_number}</span></DialogTitle>
          <DialogContent>
            <Typography>{i18nText("المبلغ:")} <span dir="ltr">{fmtRiyal(detail.amount_paid)}</span> | <Chip size="small" label={i18nText("نقدي")} /></Typography>
            <Typography>{i18nText("الفاتورة:")} <span dir="ltr">{detail.invoice_id ? invNumber[detail.invoice_id] : "-"}</span></Typography>
            <Typography sx={{ mt: 1 }}>{i18nText("سلسلة التدقيق (tamper_chain_hash): كل دفعة تضم بصمة السابقة في حسابها")}</Typography>
            <Typography dir="ltr" sx={{ fontFamily: "monospace" }}>{shortHash(detail.tamper_chain_hash)}</Typography>
            <Typography dir="ltr" variant="caption" sx={{ wordBreak: "break-all" }}>{detail.tamper_chain_hash}</Typography>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => window.open(`/print/receipt/${detail.payment_id}`, "_blank")}>{i18nText("طباعة السند")}</Button>
            <Button onClick={() => setDetail(null)}>{i18nText("إغلاق")}</Button>
          </DialogActions>
        </>)}
      </Dialog>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
