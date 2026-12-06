import { i18nText } from "../i18n";
// شاشة المشتركين (3-B): بحث خادمي + إنشاء وتعديل بلا حذف، ورسائل عربية للتكرار.
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, apiCached, hasPermission } from "../lib/api";
import { OCCUPANCY_TYPES, isValidYemeniMobile } from "../lib/day3";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";
import { downloadCsv } from "../lib/csv";

interface Subscriber {
  subscriber_id: string; station_id: string; subscriber_code: string; full_name: string;
  national_id_or_cr: string | null; primary_mobile: string; secondary_phone: string | null;
  occupancy_type: string | null; address_details: string | null;
}
interface StationOpt { station_id: string; station_name: string; station_code: string }

const OCC_LABEL: Record<string, string> = Object.fromEntries(OCCUPANCY_TYPES.map((o) => [o.value, o.label]));

export default function SubscribersPage() {
  const { me } = useAuth();
  const canManage = hasPermission(me, "subscribers.create");
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const { rows, loading, error, reload } = useResourceList<Subscriber>(`/api/v1/subscribers/${query ? `?search=${encodeURIComponent(query)}` : ""}`);
  const [dialog, setDialog] = useState<{ mode: "create" | "edit"; row?: Subscriber } | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);

  const fields = [
    { name: "station_id", label: "المحطة", type: "select" as const, required: true,
      loadOptions: async () => (await apiCached<StationOpt[]>("/api/v1/stations/")).map((s) => ({ value: s.station_id, label: `${s.station_code} — ${s.station_name}` })),
      disabled: dialog?.mode === "edit" },
    { name: "subscriber_code", label: "كود المشترك", type: "code" as const, required: true, disabled: dialog?.mode === "edit" },
    { name: "full_name", label: "الاسم الكامل", required: true },
    { name: "national_id_or_cr", label: "رقم الهوية / السجل", type: "code" as const },
    { name: "primary_mobile", label: "الجوال الأساسي", type: "code" as const, required: true, helperText: "9 أرقام تبدأ بـ7" },
    { name: "secondary_phone", label: "جوال ثانٍ", type: "code" as const },
    { name: "occupancy_type", label: "نوع الإشغال", type: "select" as const, options: OCCUPANCY_TYPES },
    { name: "address_details", label: "تفاصيل العنوان" },
  ];

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError(""); setFieldErrors({});
    const mobile = (values.primary_mobile as string) ?? "";
    if (mobile && !isValidYemeniMobile(mobile)) {
      setFieldErrors({ primary_mobile: "صيغة الجوال اليمني غير صحيحة (مثال: 771234567)" });
      setBusy(false); return;
    }
    try {
      const body: Record<string, unknown> = {};
      for (const f of fields) {
        if (dialog.mode === "edit" && (f.name === "station_id" || f.name === "subscriber_code")) continue;
        const v = values[f.name];
        if (v !== undefined && v !== "") body[f.name] = v;
      }
      if (dialog.mode === "create") {
        await api("/api/v1/subscribers/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: "أُنشئ المشترك", severity: "success" });
      } else if (dialog.row) {
        await api(`/api/v1/subscribers/${dialog.row.subscriber_id}`, { method: "PATCH", body: JSON.stringify(body) });
        setNotice({ message: "حُدّث المشترك", severity: "success" });
      }
      setDialog(null); reload();
    } catch (e) {
      const m = mapServerError(e, { duplicateMessage: "الجوال أو رقم الهوية أو الكود مستخدم من قبل" });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText("المشتركون")}</Typography>
        <Button variant="outlined" onClick={() => downloadCsv("subscribers.csv", ["الكود","الاسم","الجوال","الهوية","الإشغال"], rows.map((r) => [r.subscriber_code, r.full_name, r.primary_mobile, r.national_id_or_cr, r.occupancy_type]))}>{i18nText("تصدير CSV")}</Button>{canManage && <Button variant="contained" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة مشترك")}</Button>}
      </div>
      <div className="flex gap-2 mb-3">
        <TextField size="small" label={i18nText("بحث (اسم / كود / جوال)")} value={search} onChange={(e) => setSearch(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && setQuery(search)} />
        <Button variant="outlined" onClick={() => setQuery(search)}>{i18nText("بحث")}</Button>
        {query && <Button onClick={() => { setSearch(""); setQuery(""); }}>{i18nText("مسح")}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("الكود")}</TableCell><TableCell>{i18nText("الاسم")}</TableCell><TableCell>{i18nText("الجوال")}</TableCell><TableCell>{i18nText("الهوية")}</TableCell><TableCell>{i18nText("نوع الإشغال")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((s) => (
              <TableRow key={s.subscriber_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{s.subscriber_code}</TableCell>
                <TableCell>{s.full_name}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{s.primary_mobile}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{s.national_id_or_cr ?? "-"}</TableCell>
                <TableCell>{s.occupancy_type ? <Chip size="small" label={OCC_LABEL[s.occupancy_type] ?? s.occupancy_type} /> : "-"}</TableCell>
                {canManage && <TableCell><Button size="small" onClick={() => setDialog({ mode: "edit", row: s })}>{i18nText("تعديل")}</Button></TableCell>}
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={6}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog open={!!dialog} title={dialog?.mode === "create" ? "إضافة مشترك" : "تعديل مشترك"} fields={fields}
        initialValues={dialog?.row ? {
          station_id: dialog.row.station_id, subscriber_code: dialog.row.subscriber_code, full_name: dialog.row.full_name,
          national_id_or_cr: dialog.row.national_id_or_cr ?? "", primary_mobile: dialog.row.primary_mobile,
          secondary_phone: dialog.row.secondary_phone ?? "", occupancy_type: dialog.row.occupancy_type ?? "",
          address_details: dialog.row.address_details ?? "",
        } : {}}
        busy={busy} formError={formError} fieldErrors={fieldErrors} onSubmit={submit} onClose={() => setDialog(null)} />
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
