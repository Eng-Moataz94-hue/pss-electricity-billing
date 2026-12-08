// G4: تبويب «حسابات العدادات» — قراءة فقط من /invoices/meter-accounts + زر إصدار لنفس القراءة.
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow } from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { Notifier, type Notice } from "./Notifier";
import { api, hasPermission } from "../lib/api";
import { fmtAmount, fmtDateAden, fmtRiyal } from "../lib/day4";
import { i18nText } from "../i18n";
import { mapServerError } from "../lib/errors";
import { POLL_MS, useResourceList } from "../lib/useResourceList";

export interface MeterAccount {
  subscription_id: string; station_id: string; account_number: string;
  subscriber_id: string | null; subscriber_name: string | null;
  meter_id: string; meter_serial: string;
  last_reading_kwh: string | null; last_reading_at: string | null;
  last_invoiced_reading_kwh: string | null; last_invoiced_at: string | null;
  unbilled_kwh: string; estimated_amount: string; arrears_amount: string;
  paid_amount: string; total_due_amount: string;
  issue_reading_id: string | null; issue_period_id: string | null; issue_reason: string | null;
}

export function reasonLabel(reason: string): string {
  if (reason === "already_invoiced") return i18nText("فاتورة موجودة لهذه القراءة");
  if (reason === "no_reading") return i18nText("لا توجد قراءات بعد");
  return reason;
}

export function MeterAccountsTab() {
  const { me } = useAuth();
  const canIssue = hasPermission(me, "invoices.issue");
  const accounts = useResourceList<MeterAccount>("/api/v1/invoices/meter-accounts", POLL_MS);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [busyId, setBusyId] = useState("");
  const [err, setErr] = useState("");

  async function issue(row: MeterAccount) {
    setBusyId(row.meter_id);
    setErr("");
    try {
      const inv = await api<{ invoice_number: string }>("/api/v1/invoices/issue", {
        method: "POST",
        body: JSON.stringify({ subscription_id: row.subscription_id, period_id: row.issue_period_id, reading_id: row.issue_reading_id }),
      });
      accounts.reload();
      setNotice({ message: i18nText("صدرت الفاتورة") + " " + inv.invoice_number, severity: "success" });
    } catch (e) {
      setErr(i18nText(mapServerError(e, {
        conflictMessage: "رُفض الإصدار: توجد فاتورة لهذه القراءة، أو القراءة ليست ضمن الفترة المختارة",
      }).formMessage));
    } finally {
      setBusyId("");
    }
  }

  return (
    <div>
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr("")}>{err}</Alert>}
      {accounts.error && <Alert severity="warning" sx={{ mb: 2 }}>{accounts.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small" sx={{ minWidth: 1080 }}>
          <TableHead>
            <TableRow>
              <TableCell>{i18nText("التسلسلي")}</TableCell>
              <TableCell>{i18nText("المشترك")}</TableCell>
              <TableCell>{i18nText("آخر قراءة مفوترة")}</TableCell>
              <TableCell>{i18nText("آخر قراءة")}</TableCell>
              <TableCell>{i18nText("غير المفوتر")} (kWh)</TableCell>
              <TableCell>{i18nText("القيمة التقديرية")}</TableCell>
              <TableCell>{i18nText("المتأخرات")}</TableCell>
              <TableCell>{i18nText("المسدد")}</TableCell>
              <TableCell>{i18nText("المطلوب")}</TableCell>
              <TableCell>{i18nText("إجراءات")}</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {accounts.rows.map((row) => (
              <TableRow key={row.meter_id} hover>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{row.meter_serial}</TableCell>
                <TableCell>{row.subscriber_name ?? "—"}
                  <div dir="ltr" style={{ fontSize: 11, opacity: 0.7, textAlign: "right" }}>{row.account_number}</div>
                </TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>
                  {row.last_invoiced_reading_kwh != null ? fmtAmount(row.last_invoiced_reading_kwh) : "—"}
                  <div style={{ fontSize: 11, opacity: 0.7 }}>{row.last_invoiced_at ? fmtDateAden(row.last_invoiced_at) : ""}</div>
                </TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>
                  {row.last_reading_kwh != null ? fmtAmount(row.last_reading_kwh) : "—"}
                  <div style={{ fontSize: 11, opacity: 0.7 }}>{row.last_reading_at ? fmtDateAden(row.last_reading_at) : ""}</div>
                </TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(row.unbilled_kwh)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>
                  {fmtRiyal(row.estimated_amount)} <Chip size="small" color="info" label={i18nText("تقديرية")} sx={{ ml: 0.5 }} />
                </TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(row.arrears_amount)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(row.paid_amount)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}><b>{fmtRiyal(row.total_due_amount)}</b></TableCell>
                <TableCell>
                  {canIssue && row.issue_reading_id ? (
                    <Button size="small" variant="contained" disabled={busyId === row.meter_id}
                      onClick={() => void issue(row)}>{i18nText("إصدار فاتورة")}</Button>
                  ) : row.issue_reason ? (
                    <span style={{ fontSize: 11, color: "#89978F" }}>{reasonLabel(row.issue_reason)}</span>
                  ) : null}
                </TableCell>
              </TableRow>
            ))}
            {!accounts.loading && accounts.rows.length === 0 && !accounts.error && (
              <TableRow><TableCell colSpan={10}>{i18nText("لا توجد اشتراكات فعّالة مربوطة بعدادات")}</TableCell></TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      <div style={{ color: "#89978F", fontSize: 11, marginTop: 8 }}>
        {i18nText("القيمة التقديرية = طاقة الاستهلاك غير المفوتر بشرائح التعرفة الحالية؛ لا تُصدر فاتورة تلقائيًا.")}
      </div>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
