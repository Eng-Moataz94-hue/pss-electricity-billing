import { i18nText } from "../i18n";
// شاشة العدادات (3-D): إنشاء وتعديل وربط/فك ربط باشتراك، ومؤشر اتصال محسوب في الواجهة.
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography } from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, apiCached, hasPermission } from "../lib/api";
import { CONNECTED_AFTER_SECONDS, fmtAden, isMeterConnected } from "../lib/day3";
import { mapServerError } from "../lib/errors";
import { MeterDetailDialog } from "../components/MeterDetailDialog";
import { POLL_MS, useResourceList } from "../lib/useResourceList";

interface Meter {
  meter_id: string; station_id: string; box_id: string | null; subscription_id: string | null;
  meter_serial: string; product_key: string | null; iot_device_name: string | null; meter_model: string;
  is_feeder_meter: boolean | null; ct_ratio: string; pt_ratio: string; digits_count: number;
  security_seal_no: string | null; initial_reading_kwh: string | null; relay_status: string | null;
  last_seen_at: string | null; rssi: number | null; status: string | null;
}
interface StationOpt { station_id: string; station_code: string; station_name: string }
interface BoxOpt { box_id: string; station_id: string; box_code: string }
interface SubOpt { subscription_id: string; station_id: string; account_number: string }

export default function MetersPage() {
  const { me } = useAuth();
  const canManage = hasPermission(me, "meters.manage");
  const { rows, loading, error, reload } = useResourceList<Meter>("/api/v1/meters/", POLL_MS);
  const [dialog, setDialog] = useState<{ mode: "create" | "edit" | "link"; row?: Meter } | null>(null);
  const [feeder, setFeeder] = useState(false);
  const [stationSel, setStationSel] = useState("");
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);
  const [detailId, setDetailId] = useState<string | null>(null); // G3
  const now = Date.now();
  const regularMeters = rows.filter((meter) => !meter.is_feeder_meter);
  const onlineMeters = regularMeters.filter((meter) => isMeterConnected(meter.last_seen_at, now)).length;
  const offlineMeters = regularMeters.length - onlineMeters;
  const feederMeters = rows.filter((meter) => meter.is_feeder_meter).length;
  const linkedMeters = regularMeters.filter((meter) => !!meter.subscription_id).length;

  async function loadBoxes() {
    const boxes = await api<BoxOpt[]>("/api/v1/distribution-boxes/");
    return boxes.filter((b) => !stationSel || b.station_id === stationSel).map((b) => ({ value: b.box_id, label: b.box_code }));
  }
  async function loadSubscriptions() {
    const subs = await api<SubOpt[]>("/api/v1/subscriptions/");
    return subs.filter((s) => !stationSel || s.station_id === stationSel).map((s) => ({ value: s.subscription_id, label: s.account_number }));
  }

  const createFields = [
    { name: "station_id", label: "المحطة", type: "select" as const, required: true,
      loadOptions: async () => (await apiCached<StationOpt[]>("/api/v1/stations/")).map((s) => ({ value: s.station_id, label: `${s.station_code} — ${s.station_name}` })) },
    { name: "box_id", label: "الصندوق", type: "select" as const, loadOptions: loadBoxes },
    { name: "meter_serial", label: "الرقم التسلسلي", type: "code" as const, required: true },
    { name: "product_key", label: "Product Key", type: "code" as const },
    { name: "iot_device_name", label: "اسم جهاز IoT", type: "code" as const },
    { name: "meter_model", label: "الموديل", required: true },
    { name: "ct_ratio", label: "CT ratio", type: "money" as const },
    { name: "pt_ratio", label: "PT ratio", type: "money" as const },
    { name: "digits_count", label: "عدد الخانات", type: "number" as const },
    { name: "security_seal_no", label: "رقم الختم الأمني", type: "code" as const },
    { name: "initial_reading_kwh", label: "القراءة الابتدائية", type: "money" as const },
    { name: "is_feeder_meter", label: "عداد مغذٍّ", type: "switch" as const },
    { name: "subscription_id", label: "الاشتراك (غير متاح للمغذّي)", type: "select" as const, loadOptions: loadSubscriptions, disabled: feeder },
  ];
  const editFields = [
    { name: "box_id", label: "الصندوق", type: "select" as const, loadOptions: loadBoxes },
    { name: "product_key", label: "Product Key", type: "code" as const },
    { name: "iot_device_name", label: "اسم جهاز IoT", type: "code" as const },
    { name: "meter_model", label: "الموديل" },
    { name: "security_seal_no", label: "رقم الختم الأمني", type: "code" as const },
    { name: "relay_status", label: "حالة الريلاي", type: "select" as const, options: [{ value: "on", label: "موصول" }, { value: "off", label: "مفصول" }] },
    { name: "status", label: "الحالة", type: "select" as const, options: [{ value: "active", label: "نشط" }, { value: "inactive", label: "غير نشط" }] },
  ];
  const linkFields = [
    { name: "subscription_id", label: "الاشتراك", type: "select" as const, loadOptions: loadSubscriptions },
  ];

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError(""); setFieldErrors({});
    try {
      if (dialog.mode === "create") {
        const body: Record<string, unknown> = {};
        for (const f of createFields) {
          const v = values[f.name];
          if (v === undefined || v === "") continue;
          if (f.name === "digits_count") body[f.name] = Number(v);
          else if (f.name === "is_feeder_meter") body[f.name] = v === true;
          else body[f.name] = v;
        }
        if (body.is_feeder_meter === true) delete body.subscription_id;
        await api("/api/v1/meters/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: i18nText("أُنشئ العداد"), severity: "success" });
      } else if (dialog.mode === "edit" && dialog.row) {
        const body: Record<string, unknown> = {};
        for (const f of editFields) { const v = values[f.name]; if (v !== undefined && v !== "") body[f.name] = v; }
        await api(`/api/v1/meters/${dialog.row.meter_id}`, { method: "PATCH", body: JSON.stringify(body) });
        setNotice({ message: i18nText("حُدّث العداد"), severity: "success" });
      } else if (dialog.mode === "link" && dialog.row) {
        const v = values.subscription_id as string | undefined;
        await api(`/api/v1/meters/${dialog.row.meter_id}`, { method: "PATCH", body: JSON.stringify({ subscription_id: v || null }) });
        setNotice({ message: i18nText(v ? "رُبط العداد بالاشتراك" : "فُكّ ربط العداد"), severity: "success" });
      }
      setDialog(null); reload();
    } catch (e) {
      const m = mapServerError(e, {
        duplicateMessage: "الرقم التسلسلي أو رقم الختم مستخدم من قبل",
        conflictMessage: feeder || dialog.row?.is_feeder_meter ? "لا يمكن ربط عداد مغذٍّ باشتراك" : undefined,
      });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  const fields = dialog?.mode === "edit" ? editFields : dialog?.mode === "link" ? linkFields : createFields;
  return (
    <div>
      <div className="page-heading">
        <div><h1>{i18nText("إدارة العدادات")}</h1><div className="page-subtitle">{i18nText("مراقبة الاتصال والقياسات وربط العدادات باشتراكات المشتركين.")}</div></div>
        <div className="page-actions">{canManage && <Button variant="contained" onClick={() => { setFeeder(false); setStationSel(""); setDialog({ mode: "create" }); }}>{i18nText("إضافة عداد")}</Button>}</div>
      </div>
      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("إجمالي العدادات")}</span><strong>{rows.length}</strong><span className="module-metric-note">{feederMeters} عداد مغذٍّ</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("متصلة الآن")}</span><strong className="module-tone-success">{onlineMeters}</strong><span className="module-metric-note">ظهرت خلال {CONNECTED_AFTER_SECONDS / 60} دقائق</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("غير متصلة")}</span><strong className={offlineMeters ? "module-tone-warning" : ""}>{offlineMeters}</strong><span className="module-metric-note">{i18nText("تحتاج التحقق من الاتصال")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("مرتبطة باشتراك")}</span><strong>{linkedMeters}</strong><span className="module-metric-note">{i18nText("من العدادات غير المغذية")}</span></article>
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("التسلسلي")}</TableCell><TableCell>{i18nText("اسم IoT")}</TableCell><TableCell>{i18nText("الموديل")}</TableCell><TableCell>CT</TableCell>
            <TableCell>{i18nText("الريلاي")}</TableCell><TableCell>{i18nText("آخر ظهور")}</TableCell><TableCell>RSSI</TableCell><TableCell>{i18nText("الاتصال")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((m) => {
              const online = isMeterConnected(m.last_seen_at, now);
              return (
                <TableRow key={m.meter_id}>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{m.meter_serial}{m.is_feeder_meter ? <Chip size="small" label={i18nText("مغذٍّ")} color="info" sx={{ mr: 1 }} /> : null}</TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{m.iot_device_name ?? "-"}</TableCell>
                  <TableCell>{m.meter_model}</TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{m.ct_ratio}</TableCell>
                  <TableCell>{m.relay_status === "on" ? i18nText("موصول") : m.relay_status === "off" ? i18nText("مفصول") : "-"}</TableCell>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAden(m.last_seen_at)}</TableCell>
                  <TableCell>{m.rssi ?? "-"}</TableCell>
                  <TableCell><Chip size="small" label={i18nText(online ? "متصل" : "غير متصل")} color={online ? "success" : "default"} title={i18nText("الحد:") + " " + CONNECTED_AFTER_SECONDS + " " + i18nText("ثانية")} /></TableCell>
                  <TableCell>
                    <Button size="small" onClick={() => setDetailId(m.meter_id)}>{i18nText("تفاصيل")}</Button>
                    {canManage && (
                      <>
                        <Button size="small" onClick={() => { setStationSel(m.station_id); setDialog({ mode: "edit", row: m }); }}>{i18nText("تعديل")}</Button>
                        {!m.is_feeder_meter && (
                          <Button size="small" color={m.subscription_id ? "warning" : "primary"}
                            onClick={() => { setStationSel(m.station_id); setDialog({ mode: "link", row: m }); }}>
                            {i18nText(m.subscription_id ? "فك الربط" : "ربط باشتراك")}
                          </Button>
                        )}
                      </>
                    )}
                  </TableCell>
                </TableRow>
              );
            })}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={9}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog open={!!dialog}
        title={dialog?.mode === "create" ? "إضافة عداد" : dialog?.mode === "edit" ? "تعديل عداد" : dialog?.row?.subscription_id ? "فك ربط العداد" : "ربط العداد باشتراك"}
        fields={fields}
        initialValues={dialog?.mode === "create" ? { ct_ratio: "1", pt_ratio: "1", digits_count: "6" } :
          dialog?.mode === "edit" && dialog.row ? {
            box_id: dialog.row.box_id ?? "", product_key: dialog.row.product_key ?? "", iot_device_name: dialog.row.iot_device_name ?? "",
            meter_model: dialog.row.meter_model, security_seal_no: dialog.row.security_seal_no ?? "",
            relay_status: dialog.row.relay_status ?? "", status: dialog.row.status ?? "",
          } : dialog?.mode === "link" && dialog.row ? { subscription_id: dialog.row.subscription_id ?? "" } : {}}
        onValuesChange={(v) => {
          if (dialog?.mode === "create") { setFeeder(v.is_feeder_meter === true); if (typeof v.station_id === "string") setStationSel(v.station_id); }
          if (dialog?.mode === "edit" && typeof v.station_id === "string") setStationSel(v.station_id);
        }}
        busy={busy} formError={formError} fieldErrors={fieldErrors}
        submitLabel={dialog?.mode === "link" ? "تأكيد" : "حفظ"}
        onSubmit={submit} onClose={() => setDialog(null)} />
      <MeterDetailDialog meterId={detailId} onClose={() => setDetailId(null)} />
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
