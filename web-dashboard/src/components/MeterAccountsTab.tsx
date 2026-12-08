// G4: تبويب «حسابات العدادات» داخل شاشة الفواتير.
// يعرض استهلاكًا غير مفوتر + قيمة تقديرية (بنفس محرك الشرائح في الخادم) + متأخرات/مسدد/مطلوب،
// وزر إصدار يستدعي المسار الموجود POST /invoices/issue (بلا مسارات جديدة للإصدار).
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Tooltip, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { fmtAmount, fmtRiyal, sumDecimalStrings } from "../lib/day4";
import { mapServerError } from "../lib/errors";
import { i18nText } from "../i18n";
import {
  canIssueFrom, estimateLabel, summarizeAccounts, type MeterAccount,
} from "../lib/meterAccounts";

interface Issued { invoice_id: string; invoice_number: string; status: string | null }

export function MeterAccountsTab({ canIssue, onIssued }: {
  canIssue: boolean;
  onIssued: (message: string) => void;
}) {
  const [rows, setRows] = useState<MeterAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [onlyUnbilled, setOnlyUnbilled] = useState(true);
  const [search, setSearch] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [rowError, setRowError] = useState<{ id: string; message: string } | null>(null);

  function load() {
    setLoading(true);
    const params = new URLSearchParams();
    if (onlyUnbilled) params.set("only_unbilled", "true");
    if (search.trim()) params.set("account_number", search.trim());
    api<MeterAccount[]>(`/api/v1/invoices/meter-accounts${params.size ? `?${params}` : ""}`)
      .then((data) => { setRows(data); setError(""); })
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [onlyUnbilled, search]);

  async function issue(row: MeterAccount) {
    if (!row.reading_id || !row.period_id) return;
    setBusyId(row.subscription_id); setRowError(null);
    try {
      const invoice = await api<Issued>("/api/v1/invoices/issue", {
        method: "POST",
        body: JSON.stringify({ subscription_id: row.subscription_id, period_id: row.period_id, reading_id: row.reading_id }),
      });
      onIssued(`${i18nText("صدرت الفاتورة")} ${invoice.invoice_number}`);
      load();
    } catch (reason) {
      setRowError({ id: row.subscription_id, message: i18nText(mapServerError(reason, { conflictMessage: "رُفض الإصدار: فاتورة موجودة لهذه القراءة" }).formMessage) });
    } finally {
      setBusyId(null);
    }
  }

  const totals = summarizeAccounts(rows);
  return (
    <div>
      <div className="module-filters flex gap-2 mb-3" style={{ alignItems: "center", flexWrap: "wrap" }}>
        <TextField size="small" label={i18nText("رقم الحساب")} value={search} onChange={(e) => setSearch(e.target.value)} sx={{ minWidth: 190 }} />
        <Chip
          label={i18nText(onlyUnbilled ? "غير المفوترة فقط" : "كل الحسابات")}
          color={onlyUnbilled ? "primary" : "default"}
          onClick={() => setOnlyUnbilled((value) => !value)}
          variant={onlyUnbilled ? "filled" : "outlined"}
        />
        <span className="incoming-updated">{i18nText("القيمة التقديرية تُحسب بنفس شرائح التعرفة في الخادم؛ المعتمد عند الإصدار هو الخادم.")}</span>
      </div>
      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("استهلاك غير مفوتر")}</span><strong>{fmtAmount(totals.unbilled)} <small>kWh</small></strong><span className="module-metric-note">{rows.length} {i18nText("حساب معروض")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("متأخرات")}</span><strong className="module-tone-warning">{fmtRiyal(totals.arrears)}</strong><span className="module-metric-note">{i18nText("فواتير تجاوزت تاريخ الاستحقاق")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("المطلوب")}</span><strong>{fmtRiyal(totals.due)}</strong><span className="module-metric-note">{i18nText("الإجمالي غير الملغى ناقص المسدد")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("تقديري للإصدار")}</span><strong>{fmtRiyal(sumDecimalStrings(rows.map((row) => row.estimated_amount)))}</strong><span className="module-metric-note">{i18nText("مجموع القيم التقديرية المعروضة")}</span></article>
      </div>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small" sx={{ minWidth: 1100 }}>
          <TableHead><TableRow>
            <TableCell>{i18nText("الحساب")}</TableCell>
            <TableCell>{i18nText("المشترك")}</TableCell>
            <TableCell>{i18nText("العداد")}</TableCell>
            <TableCell>{i18nText("استهلاك غير مفوتر")}</TableCell>
            <TableCell>{i18nText("قيمة تقديرية")}</TableCell>
            <TableCell>{i18nText("متأخرات")}</TableCell>
            <TableCell>{i18nText("مسدد")}</TableCell>
            <TableCell>{i18nText("مطلوب")}</TableCell>
            <TableCell>{i18nText("إجراء")}</TableCell>
          </TableRow></TableHead>
          <TableBody>
            {rows.map((row) => {
              const issuable = canIssue && canIssueFrom(row);
              return (
                <TableRow key={row.subscription_id}>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{row.account_number}</TableCell>
                  <TableCell>{row.subscriber_name ?? "-"}<div className="account-code" dir="ltr">{row.subscriber_code ?? ""}</div></TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{row.meter_serial ?? i18nText("غير مربوط")}</TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(row.unbilled_kwh)} kWh</TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>
                    {row.estimated_amount === null
                      ? <Tooltip title={i18nText("لا يمكن التقدير")}><span className="na-pill">{i18nText(estimateLabel(row))}</span></Tooltip>
                      : <>
                        <div>{fmtRiyal(row.estimated_amount)}</div>
                        {row.estimated_breakdown.length > 0 && (
                          <div className="account-code" dir="ltr">
                            {row.estimated_breakdown.map((line) => `${fmtAmount(line.kwh)}×${fmtAmount(line.price_per_kwh)}`).join(" + ")}
                          </div>
                        )}
                      </>}
                  </TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(row.arrears)}</TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(row.paid)}</TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(row.due)}</TableCell>
                  <TableCell>
                    {issuable ? (
                      <Button size="small" variant="contained" disabled={busyId === row.subscription_id} onClick={() => void issue(row)}>
                        {i18nText("إصدار فاتورة")}
                      </Button>
                    ) : row.invoice_id ? (
                      <Chip size="small" label={row.invoice_number ?? i18nText("فاتورة موجودة")} />
                    ) : (
                      <Tooltip title={i18nText(canIssue ? "لا توجد قراءة غير مفوترة قابلة للإصدار" : "لا تملك صلاحية إصدار الفواتير")}>
                        <span className="na-pill">{i18nText("غير متاح")}</span>
                      </Tooltip>
                    )}
                    {rowError?.id === row.subscription_id && (
                      <Typography variant="caption" role="alert" sx={{ display: "block", color: "#B23B3B" }}>{rowError.message}</Typography>
                    )}
                  </TableCell>
                </TableRow>
              );
            })}
            {!loading && rows.length === 0 && !error && (
              <TableRow><TableCell colSpan={9}>{i18nText("لا توجد حسابات مطابقة — لا استهلاك غير مفوتر في النطاق الحالي.")}</TableCell></TableRow>
            )}
            {loading && rows.length === 0 && <TableRow><TableCell colSpan={9}>{i18nText("جارٍ التحميل...")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
    </div>
  );
}
