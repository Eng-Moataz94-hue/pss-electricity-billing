// الرئيسية الحية (5-F3) بطراز «غرفة التشغيل»: شريط إنذارات علوي + كتل مقاييس «رقم + سياق» + آخر القراءات.
import { Alert, Card, CardContent, Chip, Grid, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography } from "@mui/material";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { CONNECTED_AFTER_SECONDS, isMeterConnected } from "../lib/day3";
import { fmtAmount, fmtDateTimeAden, fmtRiyal } from "../lib/day4";
import { POLL_MS, useResourceList } from "../lib/useResourceList";
import { colors, radius } from "../design/tokens";
import { ALERT_TYPE, SEVERITY } from "./AlertsPage";

interface Summary {
  meters: number; subscribers: number; consumed_kwh: string;
  invoices_by_status: Record<string, { count: number; total: string }>;
  open_alerts: number; open_complaints: number; open_issues: number;
}
interface Meter { meter_id: string; meter_serial: string; last_seen_at: string | null; is_feeder_meter: boolean | null }
interface Reading { reading_id: string; meter_id: string; current_reading_kwh: string; consumed_kwh: string; reading_source: string; is_exceptional: boolean | null; recorded_at: string | null }
interface AlertRow { alert_id: string; meter_id: string; alert_type: string; severity: string; message: string; is_resolved: boolean | null; created_at: string | null }
const STATUS_AR: Record<string, string> = { issued: "صادرة", partially_paid: "مدفوعة جزئيًا", paid: "مدفوعة", overdue: "متأخرة", void: "ملغاة" };
const SEV_ORDER: Record<string, number> = { high: 0, medium: 1, low: 2 };

// كتلة مقياس: رقم كبير + سطر سياق صغير، بشريط لوني على الحافة اليمنى (بداية السطر في RTL).
function Metric({ label, value, context, tone }: { label: string; value: string | number; context?: string; tone?: string }) {
  return (
    <Card sx={tone ? { borderInlineStart: `3px solid ${tone}` } : undefined}>
      <CardContent sx={{ py: 1.5, px: 2, "&:last-child": { pb: 1.5 } }}>
        <Typography variant="caption" color="text.secondary" component="div">{label}</Typography>
        <Typography component="div" sx={{ fontSize: 30, fontWeight: 700, lineHeight: 1.25, fontVariantNumeric: "tabular-nums", color: tone ?? colors.text }}>{value}</Typography>
        {context && <Typography variant="caption" color="text.secondary" component="div">{context}</Typography>}
      </CardContent>
    </Card>
  );
}

// شريط الإنذارات المفتوحة: الأعلى شدة أولًا، يختفي عندما لا توجد إنذارات.
function AlertStrip({ alerts, serial }: { alerts: AlertRow[]; serial: Record<string, string> }) {
  const open = alerts.filter((a) => !a.is_resolved)
    .sort((a, b) => (SEV_ORDER[a.severity] ?? 9) - (SEV_ORDER[b.severity] ?? 9) || Date.parse(b.created_at ?? "0") - Date.parse(a.created_at ?? "0"))
    .slice(0, 5);
  if (open.length === 0) return null;
  return (
    <Paper component={Link} to="/alerts" sx={{ display: "block", textDecoration: "none", p: 1.5, mb: 2, border: `1px solid ${colors.danger}`, borderInlineStart: `4px solid ${colors.danger}`, backgroundColor: colors.dangerTint, borderRadius: `${radius.md}px` }}>
      <Typography variant="subtitle2" sx={{ color: colors.danger, mb: 0.5 }}>
        {open.length === alerts.filter((a) => !a.is_resolved).length ? `${open.length} إنذارات مفتوحة` : `${open.length} من ${alerts.filter((a) => !a.is_resolved).length} إنذارات مفتوحة`} — اضغط للانتقال إلى شاشة الإنذارات
      </Typography>
      {open.map((a) => (
        <Typography key={a.alert_id} variant="body2" component="div" sx={{ display: "flex", gap: 1, alignItems: "center", py: 0.25 }}>
          <Chip size="small" color={SEVERITY[a.severity]?.color ?? "default"} label={SEVERITY[a.severity]?.label ?? a.severity} />
          <span>{ALERT_TYPE[a.alert_type] ?? a.alert_type}</span>
          <span dir="ltr" style={{ color: colors.textSecondary }}>{serial[a.meter_id] ?? "-"}</span>
          {a.created_at && <span dir="ltr" style={{ color: colors.textSecondary, marginInlineStart: "auto" }}>{fmtDateTimeAden(a.created_at)}</span>}
        </Typography>
      ))}
    </Paper>
  );
}

export default function Dashboard() {
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [now, setNow] = useState(Date.now());
  const meters = useResourceList<Meter>("/api/v1/meters/?limit=200", POLL_MS);
  const readings = useResourceList<Reading>("/api/v1/readings/?limit=200", POLL_MS);
  const alerts = useResourceList<AlertRow>("/api/v1/alerts/?limit=200", POLL_MS);
  useEffect(() => {
    const load = () => api<Summary>("/api/v1/reports/summary").then((d) => { setData(d); setError(""); }).catch((e: Error) => setError(e.message));
    load(); const id = window.setInterval(() => { if (!document.hidden) load(); setNow(Date.now()); }, POLL_MS);
    return () => window.clearInterval(id);
  }, []);
  const serial = useMemo(() => Object.fromEntries(meters.rows.map((m) => [m.meter_id, m.meter_serial])), [meters.rows]);
  const regular = meters.rows.filter((m) => !m.is_feeder_meter);
  const online = regular.filter((m) => isMeterConnected(m.last_seen_at, now)).length;
  const latest = [...readings.rows].sort((a, b) => Date.parse(b.recorded_at ?? "0") - Date.parse(a.recorded_at ?? "0")).slice(0, 8);
  const openAlerts = alerts.rows.filter((a) => !a.is_resolved);
  const highCount = openAlerts.filter((a) => a.severity === "high").length;
  const medCount = openAlerts.filter((a) => a.severity === "medium").length;

  if (error) return <Alert severity="warning">{error}</Alert>;
  if (!data) return <Typography>جارٍ التحميل...</Typography>;
  const offline = regular.length - online;
  return (
    <div>
      <AlertStrip alerts={alerts.rows} serial={serial} />
      <Grid container spacing={2}>
        <Grid item xs={6} md={3}><Metric label="عدادات متصلة" value={online} tone={colors.success} context={`من أصل ${regular.length} عدادًا`} /></Grid>
        <Grid item xs={6} md={3}><Metric label="عدادات غير متصلة" value={offline} tone={offline ? colors.warningText : undefined} context={offline ? `لم تُرسل منذ أكثر من ${CONNECTED_AFTER_SECONDS / 60} دقائق` : "كل العدادات ترسل"} /></Grid>
        <Grid item xs={6} md={3}><Metric label="إنذارات مفتوحة" value={data.open_alerts} tone={data.open_alerts ? colors.danger : undefined} context={data.open_alerts ? `عالية: ${highCount} · متوسطة: ${medCount}` : "لا إنذارات"} /></Grid>
        <Grid item xs={6} md={3}><Metric label="المشتركون" value={data.subscribers} context="مشتركًا مسجلًا" /></Grid>
        <Grid item xs={6} md={3}><Metric label="الاستهلاك" value={fmtAmount(data.consumed_kwh)} context="kWh إجمالي مسجل" /></Grid>
        <Grid item xs={6} md={3}><Metric label="شكاوى مفتوحة" value={data.open_complaints} /></Grid>
        <Grid item xs={6} md={3}><Metric label="أعطال مفتوحة" value={data.open_issues} /></Grid>
        {Object.entries(data.invoices_by_status).map(([status, v]) => (
          <Grid item xs={6} md={3} key={status}>
            <Metric label={`فواتير ${STATUS_AR[status] ?? status}`} value={fmtRiyal(v.total)} context={`${v.count} فاتورة`} tone={status === "overdue" ? colors.danger : undefined} />
          </Grid>
        ))}
      </Grid>
      <Typography variant="h6" sx={{ mt: 3, mb: 1 }}>آخر القراءات <Typography component="span" variant="caption">(تحديث تلقائي كل {POLL_MS / 1000} ثانية؛ يُعدّ العداد متصلًا إن ظهر خلال {CONNECTED_AFTER_SECONDS / 60} دقائق)</Typography></Typography>
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow><TableCell>العداد</TableCell><TableCell>القراءة kWh</TableCell><TableCell>المستهلك</TableCell><TableCell>المصدر</TableCell><TableCell>الوقت (عدن)</TableCell></TableRow></TableHead>
          <TableBody>
            {latest.map((r) => (
              <TableRow key={r.reading_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{serial[r.meter_id] ?? "-"}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(r.current_reading_kwh)}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(r.consumed_kwh)} {r.is_exceptional && <Chip size="small" color="warning" label="استثنائية" />}</TableCell>
                <TableCell>{r.reading_source === "mqtt" ? "آلي (MQTT)" : "يدوي"}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtDateTimeAden(r.recorded_at)}</TableCell>
              </TableRow>
            ))}
            {latest.length === 0 && <TableRow><TableCell colSpan={5}>لا توجد قراءات بعد</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
    </div>
  );
}
