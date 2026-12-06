import { i18nText } from "../i18n";
// شاشة المحطات (E): إنشاء وتعديل وتغيير حالة. لا حذف.
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography } from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";

interface Station {
  station_id: string; station_code: string; station_name: string; city: string | null;
  complaints_phone: string | null; grace_period_days: number | null; access_status: string;
}

const CREATE_FIELDS = [
  { name: "station_code", label: "كود المحطة", type: "code" as const, required: true },
  { name: "station_name", label: "اسم المحطة", required: true },
  { name: "city", label: "المدينة" },
  { name: "complaints_phone", label: "هاتف الشكاوى", type: "code" as const },
  { name: "grace_period_days", label: "أيام السماح", type: "number" as const },
];

export default function StationsPage() {
  const { me } = useAuth();
  const { rows, loading, error, reload } = useResourceList<Station>("/api/v1/stations/");
  const canManage = hasPermission(me, "network.manage");
  const [dialog, setDialog] = useState<{ mode: "create" | "edit" | "status"; row?: Station } | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError(""); setFieldErrors({});
    try {
      if (dialog.mode === "create") {
        const body: Record<string, unknown> = {};
        for (const f of CREATE_FIELDS) {
          const v = values[f.name];
          if (v !== undefined && v !== "") body[f.name] = f.name === "grace_period_days" ? Number(v) : v;
        }
        await api("/api/v1/stations/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: "أُنشئت المحطة", severity: "success" });
      } else if (dialog.mode === "edit" && dialog.row) {
        const body: Record<string, unknown> = {};
        for (const f of CREATE_FIELDS) {
          if (f.name === "station_code") continue; // الكود غير قابل للتعديل بعد الإنشاء (قرار واجهة)
          const v = values[f.name];
          if (v !== undefined && v !== "") body[f.name] = f.name === "grace_period_days" ? Number(v) : v;
        }
        await api(`/api/v1/stations/${dialog.row.station_id}`, { method: "PATCH", body: JSON.stringify(body) });
        setNotice({ message: "حُدّثت المحطة", severity: "success" });
      } else if (dialog.mode === "status" && dialog.row) {
        const target = dialog.row.access_status === "active" ? "suspended" : "active";
        await api(`/api/v1/stations/${dialog.row.station_id}/status`, {
          method: "PATCH",
          body: JSON.stringify({ access_status: target, suspended_reason: target === "suspended" ? (values.suspended_reason as string) || null : null }),
        });
        setNotice({ message: target === "suspended" ? "عُلّقت المحطة" : "أُعيد تفعيل المحطة", severity: "success" });
      }
      setDialog(null); reload();
    } catch (e) {
      const m = mapServerError(e, { duplicateMessage: "كود المحطة مستخدم من قبل" });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  const statusFields = dialog?.mode === "status" && dialog.row?.access_status === "active"
    ? [{ name: "suspended_reason", label: "سبب الإيقاف" }] : [];

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText("المحطات")}</Typography>
        {canManage && <Button variant="contained" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة محطة")}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("الرمز")}</TableCell><TableCell>{i18nText("الاسم")}</TableCell><TableCell>{i18nText("المدينة")}</TableCell><TableCell>{i18nText("الحالة")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((s) => (
              <TableRow key={s.station_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{s.station_code}</TableCell>
                <TableCell>{s.station_name}</TableCell>
                <TableCell>{s.city ?? "-"}</TableCell>
                <TableCell><Chip size="small" label={s.access_status === "active" ? "فعّالة" : "معلّقة"} color={s.access_status === "active" ? "success" : "default"} /></TableCell>
                {canManage && (
                  <TableCell>
                    <Button size="small" onClick={() => setDialog({ mode: "edit", row: s })}>{i18nText("تعديل")}</Button>
                    <Button size="small" color={s.access_status === "active" ? "warning" : "success"}
                      onClick={() => setDialog({ mode: "status", row: s })}>
                      {s.access_status === "active" ? "إيقاف" : "تفعيل"}
                    </Button>
                  </TableCell>
                )}
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={5}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog
        open={!!dialog}
        title={dialog?.mode === "create" ? "إضافة محطة" : dialog?.mode === "edit" ? "تعديل محطة" :
          dialog?.row?.access_status === "active" ? "تأكيد إيقاف المحطة" : "تأكيد تفعيل المحطة"}
        fields={dialog?.mode === "status" ? statusFields :
          dialog?.mode === "edit" ? CREATE_FIELDS.map((f) => f.name === "station_code" ? { ...f, disabled: true } : f) : CREATE_FIELDS}
        initialValues={dialog?.row ? {
          station_code: dialog.row.station_code, station_name: dialog.row.station_name,
          city: dialog.row.city ?? "", complaints_phone: dialog.row.complaints_phone ?? "",
          grace_period_days: dialog.row.grace_period_days === null ? "" : String(dialog.row.grace_period_days),
        } : {}}
        busy={busy} formError={formError} fieldErrors={fieldErrors}
        submitLabel={dialog?.mode === "status" ? "تأكيد" : "حفظ"}
        onSubmit={submit} onClose={() => setDialog(null)}
      />
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
