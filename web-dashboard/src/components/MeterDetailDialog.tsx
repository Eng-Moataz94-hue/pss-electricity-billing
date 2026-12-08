// G3: نافذة «تفاصيل العداد» — تعرض المخزَّن فقط، والغائب «غير متوفر».
// لا أطوار B/C ولا phase_loss: القاعدة تخزّن طورًا واحدًا (voltage_ua, current_ia, power_factor).
import { Alert, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { fmtAmount, fmtDateTimeAden } from "../lib/day4";
import { i18nText } from "../i18n";
import {
  CONNECTION_WINDOW_HINT, NOT_AVAILABLE, connectionState, electricalRows, trimDecimal,
  type MeterDetailPayload,
} from "../lib/meterDetail";

export function MeterDetailDialog({ meterId, onClose }: { meterId: string | null; onClose: () => void }) {
  const [data, setData] = useState<MeterDetailPayload | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!meterId) { setData(null); setError(""); return; }
    let alive = true;
    setLoading(true); setError("");
    api<MeterDetailPayload>(`/api/v1/meters/${meterId}/detail`)
      .then((payload) => { if (alive) setData(payload); })
      .catch((reason: Error) => { if (alive) setError(reason.message); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [meterId]);

  const state = connectionState(data?.meter.last_seen_at ?? null, Date.now());
  const electrical = electricalRows(data?.last_reading ?? null);
  const missing = new Set(data?.stored_fields_missing ?? []);
  const na = (v: string | number | null | undefined) => (v === null || v === undefined || v === "" ? NOT_AVAILABLE : String(v));

  return (
    <Dialog open={!!meterId} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>
        {i18nText("تفاصيل العداد")} <span dir="ltr">{data?.meter.meter_serial ?? ""}</span>
      </DialogTitle>
      <DialogContent>
        {error && <Alert severity="error">{error}</Alert>}
        {loading && !data && <Typography>{i18nText("جارٍ التحميل...")}</Typography>}
        {data && (
          <>
            <div className="meter-detail-grid">
              <div><span>{i18nText("الموديل")}</span><strong>{na(data.meter.meter_model)}</strong></div>
              <div><span>{i18nText("اسم IoT")}</span><strong dir="ltr">{na(data.meter.iot_device_name)}</strong></div>
              <div><span>{i18nText("النوع")}</span><strong>{i18nText(data.meter.is_feeder_meter ? "عداد مغذٍّ" : "عداد مشترك")}</strong></div>
              <div><span>{i18nText("CT / PT")}</span><strong dir="ltr">{trimDecimal(data.meter.ct_ratio) ?? NOT_AVAILABLE} / {trimDecimal(data.meter.pt_ratio) ?? NOT_AVAILABLE}</strong></div>
              <div><span>{i18nText("آخر ظهور")}</span><strong dir="ltr">{state.lastSeenLabel}</strong></div>
              <div><span>{i18nText("حالة الاتصال")}</span><strong>
                {state.available
                  ? <Chip size="small" color={state.online ? "success" : "default"} label={i18nText(state.label)} title={CONNECTION_WINDOW_HINT} />
                  : <span className="na-pill">{NOT_AVAILABLE}</span>}
              </strong></div>
              <div><span>RSSI</span><strong dir="ltr">{na(data.meter.rssi)}</strong></div>
              <div><span>{i18nText("الريلاي")}</span><strong>{data.meter.relay_status === "on" ? i18nText("موصول") : data.meter.relay_status === "off" ? i18nText("مفصول") : <span className="na-pill">{NOT_AVAILABLE}</span>}</strong></div>
            </div>

            <Typography variant="subtitle2" sx={{ mt: 2, mb: 0.5 }}>{i18nText("القياسات المخزّنة (طور واحد)")}</Typography>
            <div className="meter-detail-grid">
              {electrical.map((row) => (
                <div key={row.key}><span>{i18nText(row.label)}</span>
                  <strong dir="ltr">{row.available ? row.value : <span className="na-pill">{NOT_AVAILABLE}</span>}</strong></div>
              ))}
              <div><span>{i18nText("زمن القراءة (عدن)")}</span><strong dir="ltr">{data.last_reading?.recorded_at ? fmtDateTimeAden(data.last_reading.recorded_at) : <span className="na-pill">{NOT_AVAILABLE}</span>}</strong></div>
              <div><span>{i18nText("القراءة الحالية")}</span><strong dir="ltr">{data.last_reading ? `${fmtAmount(trimDecimal(data.last_reading.current_reading_kwh))} kWh` : <span className="na-pill">{NOT_AVAILABLE}</span>}</strong></div>
              <div><span>{i18nText("الاستهلاك المحتسب")}</span><strong dir="ltr">{data.last_reading ? `${fmtAmount(trimDecimal(data.last_reading.consumed_kwh))} kWh` : <span className="na-pill">{NOT_AVAILABLE}</span>}</strong></div>
              <div><span>{i18nText("مصدر القراءة")}</span><strong>{data.last_reading ? i18nText(data.last_reading.reading_source === "mqtt" ? "MQTT (محاكٍ)" : data.last_reading.reading_source === "manual" ? "إدخال يدوي" : data.last_reading.reading_source) : <span className="na-pill">{NOT_AVAILABLE}</span>}</strong></div>
            </div>

            {!data.has_readings && (
              <Alert severity="info" sx={{ mt: 1 }}>{i18nText("لم يرسل هذا العداد أي قراءة بعد؛ لا توجد قياسات لعرضها.")}</Alert>
            )}
            {missing.size > 0 && data.has_readings && (
              <Typography variant="caption" sx={{ display: "block", mt: 1, color: "#8B9A92" }}>
                {i18nText("حقول غير مخزَّنة في القاعدة تُعرض «غير متوفر»:")} {[...missing].join(" · ")}
              </Typography>
            )}
            <Typography variant="caption" sx={{ display: "block", mt: 1, color: "#8B9A92" }}>
              {i18nText("النظام يخزّن القياس على طور واحد فقط؛ ما لا يوجد في القاعدة يُعرض «غير متوفر».")}
            </Typography>
          </>
        )}
      </DialogContent>
      <DialogActions><Button onClick={onClose}>{i18nText("إغلاق")}</Button></DialogActions>
    </Dialog>
  );
}
