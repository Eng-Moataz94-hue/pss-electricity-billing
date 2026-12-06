import { i18nText } from "../i18n";
// شاشة القراءة اليدوية (4-B): بحث عداد، عرض السابقة وCT قبل الحفظ، ونتيجة الخادم بعد الحفظ.
import { Alert, Autocomplete, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useEffect, useMemo, useState } from "react";
import { useAuth } from "../auth";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { adenLocalToIso, derivePrevious, fmtAmount, fmtDateTimeAden, periodForInstant, previewConsumption, sumDecimalStrings, type PeriodLite, type ReadingLite } from "../lib/day4";
import { mapServerError } from "../lib/errors";
import { POLL_MS, useResourceList } from "../lib/useResourceList";
import { downloadCsv } from "../lib/csv";
import { colors } from "../design/tokens";

interface Meter { meter_id: string; station_id: string; meter_serial: string; ct_ratio: string; initial_reading_kwh: string | null; is_feeder_meter: boolean | null }
interface Reading extends ReadingLite {
  reading_id: string; previous_reading_kwh: string; ct_ratio_applied: string; consumed_kwh: string;
  reading_source: string; is_exceptional: boolean | null; exception_reason: string | null;
}

export default function ReadingsPage() {
  const { me } = useAuth();
  const canEnter = hasPermission(me, "readings.manual_entry");
  const readings = useResourceList<Reading>("/api/v1/readings/?limit=200", POLL_MS);
  const meters = useResourceList<Meter>("/api/v1/meters/?limit=200");
  const periods = useResourceList<PeriodLite>("/api/v1/billing-periods/?limit=200");
  const [open, setOpen] = useState(false);
  const [meter, setMeter] = useState<Meter | null>(null);
  const [current, setCurrent] = useState("");
  const [when, setWhen] = useState("");
  const [meterReadings, setMeterReadings] = useState<Reading[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [result, setResult] = useState<Reading | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const meterLabel = useMemo(() => Object.fromEntries(meters.rows.map((m) => [m.meter_id, m.meter_serial])), [meters.rows]);

  useEffect(() => {
    if (!meter) { setMeterReadings([]); return; }
    api<Reading[]>(`/api/v1/readings/?meter_id=${meter.meter_id}&limit=200`).then(setMeterReadings).catch(() => setMeterReadings([]));
  }, [meter, result]);

  const prev = meter ? derivePrevious(meterReadings, meter.initial_reading_kwh) : null;
  const whenIso = when ? adenLocalToIso(when) : new Date().toISOString();
  const period = meter && whenIso ? periodForInstant(periods.rows, meter.station_id, whenIso) : undefined;
  const preview = meter && prev !== null && current !== "" ? previewConsumption(prev, current, meter.ct_ratio) : null;
  const below = preview?.exceptional ?? false;
  const mqttCount = readings.rows.filter((reading) => reading.reading_source === "mqtt").length;
  const manualCount = readings.rows.filter((reading) => reading.reading_source === "manual").length;
  const exceptionalCount = readings.rows.filter((reading) => !!reading.is_exceptional).length;
  const loadedConsumption = sumDecimalStrings(readings.rows.map((reading) => reading.consumed_kwh));

  function reset() { setMeter(null); setCurrent(""); setWhen(""); setErr(""); setResult(null); }

  async function save() {
    if (!meter) return;
    setBusy(true); setErr("");
    try {
      const body: Record<string, unknown> = { meter_id: meter.meter_id, current_reading_kwh: current };
      const iso = when ? adenLocalToIso(when) : undefined;
      if (iso) body.recorded_at = iso;
      const r = await api<Reading>("/api/v1/readings/manual", { method: "POST", body: JSON.stringify(body) });
      setResult(r); readings.reload();
      setNotice({ message: i18nText("حُفظت القراءة"), severity: "success" });
    } catch (e) {
      setErr(i18nText(mapServerError(e, { conflictMessage: "رُفضت القراءة: لا فترة مفتوحة تغطي هذا التاريخ، أو التاريخ في المستقبل" }).formMessage));
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="page-heading">
        <div><h1>{i18nText("سجل القراءات")}</h1><div className="page-subtitle">{i18nText("متابعة القراءات الآلية واليدوية ومراجعة الاستهلاك والقراءات الاستثنائية.")}</div></div>
        <div className="page-actions">
          <Button variant="outlined" onClick={() => downloadCsv("readings.csv", ["العداد","السابقة","الحالية","CT","المستهلك","المصدر","استثنائية","التاريخ"], readings.rows.map((r) => [meterLabel[r.meter_id], r.previous_reading_kwh, r.current_reading_kwh, r.ct_ratio_applied, r.consumed_kwh, r.reading_source, r.is_exceptional ? "نعم" : "لا", r.recorded_at]))}>{i18nText("تصدير CSV")}</Button>
          {canEnter && <Button variant="contained" onClick={() => { reset(); setOpen(true); }}>{i18nText("إدخال قراءة يدوية")}</Button>}
        </div>
      </div>
      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("القراءات المحمّلة")}</span><strong>{readings.rows.length}</strong><span className="module-metric-note">{i18nText("حتى 200 سجل في هذا العرض")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("استهلاك السجلات")}</span><strong>{fmtAmount(loadedConsumption)} <small>kWh</small></strong><span className="module-metric-note">{i18nText("مجموع الاستهلاك المعروض")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("قراءات MQTT")}</span><strong>{mqttCount}</strong><span className="module-metric-note">{i18nText("استقبال آلي / محاكاة")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("يدوية / استثنائية")}</span><strong>{manualCount} / {exceptionalCount}</strong><span className="module-metric-note">{i18nText("سجلات تتطلب مراجعة عند الحاجة")}</span></article>
      </div>
      {readings.error && <Alert severity="error" sx={{ mb: 2 }}>{readings.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("العداد")}</TableCell><TableCell>{i18nText("السابقة")}</TableCell><TableCell>{i18nText("الحالية")}</TableCell><TableCell>CT</TableCell>
            <TableCell>{i18nText("المستهلك kWh")}</TableCell><TableCell>{i18nText("المصدر")}</TableCell><TableCell>{i18nText("استثنائية")}</TableCell><TableCell>{i18nText("التاريخ (عدن)")}</TableCell>
          </TableRow></TableHead>
          <TableBody>
            {readings.rows.map((r) => (
              <TableRow key={r.reading_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{meterLabel[r.meter_id] ?? r.meter_id.slice(0, 8)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(r.previous_reading_kwh)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(r.current_reading_kwh)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(r.ct_ratio_applied)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(r.consumed_kwh)}</TableCell>
                <TableCell>{i18nText(r.reading_source === "manual" ? "يدوي" : r.reading_source)}</TableCell>
                <TableCell>{r.is_exceptional ? <Chip size="small" color="warning" label={i18nText("استثنائية")} /> : "-"}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtDateTimeAden(r.recorded_at)}</TableCell>
              </TableRow>
            ))}
            {!readings.loading && readings.rows.length === 0 && <TableRow><TableCell colSpan={8}>{i18nText("لا توجد قراءات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={open} onClose={() => !busy && setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{i18nText("إدخال قراءة يدوية")}</DialogTitle>
        <DialogContent>
          {err && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{err}</div>}
          {!result && (<>
            <Autocomplete options={meters.rows.filter((m) => !m.is_feeder_meter)} value={meter} onChange={(_, v) => setMeter(v)}
              getOptionLabel={(m) => m.meter_serial} isOptionEqualToValue={(a, b) => a.meter_id === b.meter_id}
              renderInput={(p) => <TextField {...p} margin="dense" label={i18nText("العداد (ابحث بالرقم التسلسلي)")} required />} />
            {meter && prev !== null && (
              <Alert severity="info" sx={{ my: 1 }}>
                <span dir="ltr">{i18nText("القراءة السابقة:")} <b>{fmtAmount(prev)}</b> {i18nText("kWh | نسبة CT المطبّقة:")} <b>{fmtAmount(meter.ct_ratio)}</b></span>
              </Alert>
            )}
            <TextField fullWidth margin="dense" label={i18nText("القراءة الحالية (تراكمية kWh)")} required value={current}
              onChange={(e) => setCurrent(e.target.value)} inputProps={{ inputMode: "decimal", dir: "ltr", style: { textAlign: "left" } }} />
            <TextField fullWidth margin="dense" type="datetime-local" label={i18nText("تاريخ القراءة (توقيت عدن، اختياري: الافتراضي الآن)")}
              InputLabelProps={{ shrink: true }} value={when} onChange={(e) => setWhen(e.target.value)} />
            {meter && (period
              ? <Alert severity="success" sx={{ mt: 1 }}>{i18nText("الفترة المفتوحة التي ستُسجَّل عليها:")} <b dir="ltr">{period.period_code}</b></Alert>
              : <Alert severity="warning" sx={{ mt: 1 }}>{i18nText("لا توجد فترة مفتوحة تغطي هذا التاريخ؛ سيرفض الخادم القراءة.")}</Alert>)}
            {below && <Alert severity="warning" sx={{ mt: 1 }}>{i18nText("تحذير: القراءة أقل من السابقة. سيعلّمها الخادم استثنائية باستهلاك صفر.")}</Alert>}
            {preview && !below && <Typography sx={{ mt: 1 }} dir="ltr">Preview consumption: {fmtAmount(preview.consumed)} kWh</Typography>}
          </>)}
          {result && (
            <div>
              <Alert severity={result.is_exceptional ? "warning" : "success"} sx={{ mb: 1 }}>
                {i18nText(result.is_exceptional ? "حُفظت كقراءة استثنائية (الاستهلاك صفر)" : "حُفظت القراءة")}
              </Alert>
              <Typography dir="ltr">{i18nText("الاستهلاك المحسوب (الخادم):")} <b>{fmtAmount(result.consumed_kwh)}</b> kWh</Typography>
              <Typography dir="ltr">{i18nText("السابقة")} {fmtAmount(result.previous_reading_kwh)} → {i18nText("الحالية")} {fmtAmount(result.current_reading_kwh)} × CT {fmtAmount(result.ct_ratio_applied)}</Typography>
              {result.is_exceptional && <Typography>السبب: {i18nText(result.exception_reason ?? "")}</Typography>}
            </div>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)} disabled={busy}>{i18nText(result ? "إغلاق" : "إلغاء")}</Button>
          {!result && <Button variant="contained" onClick={() => void save()} disabled={busy || !meter || current === ""}>{i18nText("حفظ")}</Button>}
        </DialogActions>
      </Dialog>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
