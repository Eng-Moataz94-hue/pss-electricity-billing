import { i18nText } from "../i18n";
// شاشة المناطق (F): إنشاء (مع منطقة أب اختيارية من نفس المحطة) وتعديل الاسم والحالة. لا حذف.
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography } from "@mui/material";
import { useMemo, useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";

interface Area { area_id: string; station_id: string; area_code: string; area_name: string; parent_area_id: string | null; is_active: boolean }
interface Station { station_id: string; station_name: string }

export default function AreasPage() {
  const { me } = useAuth();
  const { rows, loading, error, reload } = useResourceList<Area>("/api/v1/areas/");
  const { rows: stations } = useResourceList<Station>("/api/v1/stations/");
  const canManage = hasPermission(me, "network.manage");
  const [dialog, setDialog] = useState<{ mode: "create" | "edit"; row?: Area } | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);
  const [stationFilter, setStationFilter] = useState("");

  const stationName = useMemo(() => Object.fromEntries(stations.map((s) => [s.station_id, s.station_name])), [stations]);
  const areaName = useMemo(() => Object.fromEntries(rows.map((a) => [a.area_id, a.area_name])), [rows]);

  const fields = useMemo(() => {
    const base = [
      { name: "station_id", label: "المحطة", type: "select" as const, required: true,
        options: stations.map((s) => ({ value: s.station_id, label: s.station_name })) },
      { name: "area_code", label: "كود المنطقة", type: "code" as const, required: true },
      { name: "area_name", label: "اسم المنطقة", required: true },
    ];
    if (dialog?.mode === "create") {
      const sid = stationFilter;
      return [...base, {
        name: "parent_area_id", label: "المنطقة الأب (اختياري)", type: "select" as const,
        options: [{ value: "", label: "بلا أب" }, ...rows.filter((a) => !sid || a.station_id === sid).map((a) => ({ value: a.area_id, label: a.area_name }))],
      }];
    }
    return [...base, { name: "is_active", label: "فعّالة", type: "switch" as const }];
  }, [dialog, stations, rows, stationFilter]);

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError(""); setFieldErrors({});
    try {
      if (dialog.mode === "create") {
        const body: Record<string, unknown> = {
          station_id: values.station_id, area_code: values.area_code, area_name: values.area_name,
        };
        if (values.parent_area_id) body.parent_area_id = values.parent_area_id;
        await api("/api/v1/areas/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: "أُنشئت المنطقة", severity: "success" });
      } else if (dialog.row) {
        const body: Record<string, unknown> = { area_name: values.area_name, is_active: values.is_active === true };
        await api(`/api/v1/areas/${dialog.row.area_id}`, { method: "PATCH", body: JSON.stringify(body) });
        setNotice({ message: "حُدّثت المنطقة", severity: "success" });
      }
      setDialog(null); setStationFilter(""); reload();
    } catch (e) {
      const m = mapServerError(e, { duplicateMessage: "كود المنطقة مستخدم من قبل" });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText("المناطق")}</Typography>
        {canManage && <Button variant="contained" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة منطقة")}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("الرمز")}</TableCell><TableCell>{i18nText("الاسم")}</TableCell><TableCell>{i18nText("المحطة")}</TableCell><TableCell>{i18nText("الأب")}</TableCell><TableCell>{i18nText("فعّالة")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((a) => (
              <TableRow key={a.area_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{a.area_code}</TableCell>
                <TableCell>{a.area_name}</TableCell>
                <TableCell>{stationName[a.station_id] ?? "-"}</TableCell>
                <TableCell>{a.parent_area_id ? areaName[a.parent_area_id] ?? "-" : "-"}</TableCell>
                <TableCell><Chip size="small" label={a.is_active ? "نعم" : "لا"} color={a.is_active ? "success" : "default"} /></TableCell>
                {canManage && <TableCell><Button size="small" onClick={() => setDialog({ mode: "edit", row: a })}>{i18nText("تعديل")}</Button></TableCell>}
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={6}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog
        open={!!dialog}
        title={dialog?.mode === "create" ? "إضافة منطقة" : "تعديل منطقة"}
        fields={fields}
        initialValues={dialog?.row ? {
          station_id: dialog.row.station_id, area_code: dialog.row.area_code,
          area_name: dialog.row.area_name, is_active: dialog.row.is_active,
        } : {}}
        busy={busy} formError={formError} fieldErrors={fieldErrors}
        onSubmit={submit} onClose={() => { setDialog(null); setStationFilter(""); }}
        onValuesChange={(v) => setStationFilter((v.station_id as string) ?? "")}
      />
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
