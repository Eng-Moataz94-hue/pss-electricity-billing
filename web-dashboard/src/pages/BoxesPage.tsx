import { i18nText } from "../i18n";
// شاشة صناديق التوزيع (G): إنشاء وتعديل فقط — الجدول بلا عمود تعطيل ولا حذف (موثق في القرارات).
import { Alert, Button, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography } from "@mui/material";
import { useMemo, useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";

interface Box {
  box_id: string; station_id: string; area_id: string | null; box_code: string;
  area_name: string; neighborhood: string; street_address: string; cable_type: string;
  gateway_mac: string | null; gps_lat: string | null; gps_lng: string | null;
}
interface Area { area_id: string; station_id: string; area_name: string }
interface Station { station_id: string; station_name: string }

const MAC_RE = /^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$/;

export default function BoxesPage() {
  const { me } = useAuth();
  const { rows, loading, error, reload } = useResourceList<Box>("/api/v1/distribution-boxes/");
  const { rows: areas } = useResourceList<Area>("/api/v1/areas/");
  const { rows: stations } = useResourceList<Station>("/api/v1/stations/");
  const canManage = hasPermission(me, "network.manage");
  const [dialog, setDialog] = useState<{ mode: "create" | "edit"; row?: Box } | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);
  const [stationSel, setStationSel] = useState("");

  const stationName = useMemo(() => Object.fromEntries(stations.map((s) => [s.station_id, s.station_name])), [stations]);

  const fields = useMemo(() => {
    const sid = dialog?.mode === "edit" && dialog.row ? dialog.row.station_id : stationSel;
    return [
      { name: "station_id", label: "المحطة", type: "select" as const, required: true, disabled: dialog?.mode === "edit",
        options: stations.map((s) => ({ value: s.station_id, label: s.station_name })) },
      { name: "area_id", label: "المنطقة (اختياري)", type: "select" as const,
        options: [{ value: "", label: "بلا منطقة" }, ...areas.filter((a) => !sid || a.station_id === sid).map((a) => ({ value: a.area_id, label: a.area_name }))] },
      { name: "box_code", label: "كود الصندوق", type: "code" as const, required: true, disabled: dialog?.mode === "edit" },
      { name: "area_name", label: "اسم المنطقة (كما يظهر على الصندوق)", required: true },
      { name: "neighborhood", label: "الحي", required: true },
      { name: "street_address", label: "العنوان", required: true },
      { name: "cable_type", label: "نوع الكابل", type: "code" as const, required: true, helperText: "كود ثابت مثل AAAC-70" },
      { name: "gateway_mac", label: "عنوان MAC للبوابة (اختياري)", type: "code" as const, helperText: "صيغة AA:BB:CC:DD:EE:FF وفريد" },
      { name: "gps_lat", label: "خط العرض (اختياري)", type: "money" as const },
      { name: "gps_lng", label: "خط الطول (اختياري)", type: "money" as const },
    ];
  }, [dialog, stations, areas, stationSel]);

  async function submit(values: FormValues) {
    if (!dialog) return;
    // تحقق واجهة للراحة فقط؛ الخادم هو المرجع.
    const mac = (values.gateway_mac as string) ?? "";
    if (mac && !MAC_RE.test(mac)) {
      setFormError(""); setFieldErrors({ gateway_mac: "صيغة MAC غير صحيحة (AA:BB:CC:DD:EE:FF)" });
      return;
    }
    setBusy(true); setFormError(""); setFieldErrors({});
    try {
      const body: Record<string, unknown> = {};
      for (const f of fields) {
        if (f.disabled) continue;
        const v = values[f.name];
        if (v === undefined || v === "") continue;
        body[f.name] = v; // الأرقام تُرسل نصًا؛ الخادم يحوّلها إلى Decimal
      }
      if (dialog.mode === "create") {
        await api("/api/v1/distribution-boxes/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: "أُنشئ الصندوق", severity: "success" });
      } else if (dialog.row) {
        await api(`/api/v1/distribution-boxes/${dialog.row.box_id}`, { method: "PATCH", body: JSON.stringify(body) });
        setNotice({ message: "حُدّث الصندوق", severity: "success" });
      }
      setDialog(null); setStationSel(""); reload();
    } catch (e) {
      const m = mapServerError(e, { duplicateMessage: "كود الصندوق أو عنوان MAC مستخدم من قبل" });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText("صناديق التوزيع")}</Typography>
        {canManage && <Button variant="contained" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة صندوق")}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("الرمز")}</TableCell><TableCell>{i18nText("المحطة")}</TableCell><TableCell>{i18nText("الحي")}</TableCell><TableCell>{i18nText("العنوان")}</TableCell><TableCell>{i18nText("نوع الكابل")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((b) => (
              <TableRow key={b.box_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{b.box_code}</TableCell>
                <TableCell>{stationName[b.station_id] ?? "-"}</TableCell>
                <TableCell>{b.neighborhood}</TableCell>
                <TableCell>{b.street_address}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{b.cable_type}</TableCell>
                {canManage && <TableCell><Button size="small" onClick={() => setDialog({ mode: "edit", row: b })}>{i18nText("تعديل")}</Button></TableCell>}
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={6}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog
        open={!!dialog}
        title={dialog?.mode === "create" ? "إضافة صندوق توزيع" : "تعديل صندوق توزيع"}
        fields={fields}
        initialValues={dialog?.row ? {
          station_id: dialog.row.station_id, area_id: dialog.row.area_id ?? "", box_code: dialog.row.box_code,
          area_name: dialog.row.area_name, neighborhood: dialog.row.neighborhood, street_address: dialog.row.street_address,
          cable_type: dialog.row.cable_type, gateway_mac: dialog.row.gateway_mac ?? "",
          gps_lat: dialog.row.gps_lat ?? "", gps_lng: dialog.row.gps_lng ?? "",
        } : {}}
        busy={busy} formError={formError} fieldErrors={fieldErrors}
        onSubmit={submit} onClose={() => { setDialog(null); setStationSel(""); }}
        onValuesChange={(v) => setStationSel((v.station_id as string) ?? "")}
      />
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
