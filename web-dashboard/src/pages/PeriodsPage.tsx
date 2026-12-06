import { i18nText } from "../i18n";
// شاشة فترات الفوترة (3-E): إنشاء وفتح/إغلاق بتأكيد. لا تداخل يُتحقق منه في الواجهة؛ الخادم مرجع الرفض.
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography } from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, apiCached, hasPermission } from "../lib/api";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";

interface Period {
  period_id: string; station_id: string; period_code: string; period_name: string;
  fiscal_year: number; period_number: number; start_date: string; end_date: string;
  period_days: number | null; status: string | null;
}
interface StationOpt { station_id: string; station_code: string; station_name: string }

const CREATE_FIELDS = [
  { name: "station_id", label: "المحطة", type: "select" as const, required: true,
    loadOptions: async () => (await apiCached<StationOpt[]>("/api/v1/stations/")).map((s) => ({ value: s.station_id, label: `${s.station_code} — ${s.station_name}` })) },
  { name: "period_code", label: "كود الفترة", type: "code" as const, required: true, helperText: "مثال: 2026-11" },
  { name: "period_name", label: "اسم الفترة", required: true },
  { name: "fiscal_year", label: "السنة المالية", type: "number" as const, required: true },
  { name: "period_number", label: "رقم الفترة (1-12)", type: "number" as const, required: true },
  { name: "start_date", label: "تاريخ البداية", type: "date" as const, required: true },
  { name: "end_date", label: "تاريخ النهاية", type: "date" as const, required: true },
];

export default function PeriodsPage() {
  const { me } = useAuth();
  const canManage = hasPermission(me, "billing.manage");
  const { rows, loading, error, reload } = useResourceList<Period>("/api/v1/billing-periods/");
  const [dialog, setDialog] = useState<{ mode: "create" | "status"; row?: Period } | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError(""); setFieldErrors({});
    try {
      if (dialog.mode === "create") {
        if (values.start_date && values.end_date && String(values.end_date) <= String(values.start_date)) {
          setFieldErrors({ end_date: "تاريخ النهاية يجب أن يكون بعد البداية" });
          setBusy(false); return;
        }
        const body: Record<string, unknown> = {};
        for (const f of CREATE_FIELDS) {
          const v = values[f.name];
          if (v === undefined || v === "") continue;
          body[f.name] = (f.name === "fiscal_year" || f.name === "period_number") ? Number(v) : v;
        }
        await api("/api/v1/billing-periods/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: "أُنشئت الفترة", severity: "success" });
      } else if (dialog.row) {
        const target = dialog.row.status === "open" ? "closed" : "open";
        await api(`/api/v1/billing-periods/${dialog.row.period_id}`, { method: "PATCH", body: JSON.stringify({ status: target }) });
        setNotice({ message: target === "closed" ? "أُغلقت الفترة" : "أُعيد فتح الفترة", severity: "success" });
      }
      setDialog(null); reload();
    } catch (e) {
      const m = mapServerError(e, { duplicateMessage: "كود الفترة مستخدم من قبل",
        conflictMessage: dialog?.mode === "status" && dialog.row?.status === "closed" ? "لا يمكن إعادة فتح فترة مغلقة (رفض الخادم)" : undefined });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText("فترات الفوترة")}</Typography>
        {canManage && <Button variant="contained" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة فترة")}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("الكود")}</TableCell><TableCell>{i18nText("الاسم")}</TableCell><TableCell>{i18nText("السنة")}</TableCell><TableCell>{i18nText("الرقم")}</TableCell>
            <TableCell>{i18nText("من")}</TableCell><TableCell>{i18nText("إلى")}</TableCell><TableCell>{i18nText("الأيام")}</TableCell><TableCell>{i18nText("الحالة")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((p) => (
              <TableRow key={p.period_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{p.period_code}</TableCell>
                <TableCell>{p.period_name}</TableCell>
                <TableCell>{p.fiscal_year}</TableCell>
                <TableCell>{p.period_number}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{p.start_date}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{p.end_date}</TableCell>
                <TableCell>{p.period_days ?? "-"}</TableCell>
                <TableCell><Chip size="small" label={p.status === "open" ? "مفتوحة" : "مغلقة"} color={p.status === "open" ? "success" : "default"} /></TableCell>
                {canManage && (
                  <TableCell>
                    <Button size="small" color={p.status === "open" ? "warning" : "success"} onClick={() => setDialog({ mode: "status", row: p })}>
                      {p.status === "open" ? "إغلاق" : "إعادة فتح"}
                    </Button>
                  </TableCell>
                )}
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={9}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog open={!!dialog}
        title={dialog?.mode === "create" ? "إضافة فترة فوترة" : dialog?.row?.status === "open" ? `تأكيد إغلاق الفترة ${dialog.row.period_code}` : `إعادة فتح الفترة ${dialog?.row?.period_code ?? ""}`}
        fields={dialog?.mode === "create" ? CREATE_FIELDS : []}
        initialValues={{}}
        busy={busy} formError={formError} fieldErrors={fieldErrors}
        submitLabel={dialog?.mode === "status" ? "تأكيد" : "حفظ"}
        onSubmit={submit} onClose={() => setDialog(null)} />
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
