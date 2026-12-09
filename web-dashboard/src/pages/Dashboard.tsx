import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Alert, Button } from "@mui/material";
import { useAuth } from "../auth";
import { api, hasPermission } from "../lib/api";
import { CONNECTED_AFTER_SECONDS, isMeterConnected } from "../lib/day3";
import { fmtAmount, fmtDateTimeAden } from "../lib/day4";
import { currentI18nLanguage, i18nText } from "../i18n";
import { POLL_MS, useResourceList } from "../lib/useResourceList";
import { LATEST_READINGS_POLL_MS, latestReadings, readingSourceKind, sourceLabel } from "../lib/incoming";

interface Summary {
  meters: number;
  subscribers: number;
  consumed_kwh: string;
  invoices_by_status: Record<string, { count: number; total: string }>;
  open_alerts: number;
  open_complaints: number;
  open_issues: number;
}
interface Meter {
  meter_id: string;
  meter_serial: string;
  last_seen_at: string | null;
  is_feeder_meter: boolean | null;
  rssi?: number | null;
}
interface Reading {
  reading_id: string;
  meter_id: string;
  current_reading_kwh: string;
  consumed_kwh: string;
  reading_source: string;
  is_exceptional: boolean | null;
  recorded_at: string | null;
}
interface AlertRow {
  alert_id: string;
  meter_id: string;
  alert_type: string;
  severity: string;
  message: string;
  is_resolved: boolean | null;
  created_at: string | null;
}
interface TrendPoint { key: string; label: string; value: number }

const ALERT_LABELS: Record<string, string> = {
  reading_regression: "تراجع في قراءة العداد",
  consumption_spike: "قفزة غير معتادة في الاستهلاك",
  meter_silent: "انقطاع اتصال العداد",
};
const INVOICE_LABELS: Record<string, string> = {
  issued: "صادرة",
  partially_paid: "مدفوعة جزئيًا",
  paid: "مدفوعة",
  overdue: "متأخرة",
  void: "ملغاة",
};

function dateKey(value: string): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Aden", year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(new Date(value));
  const get = (type: string) => parts.find((part) => part.type === type)?.value ?? "00";
  return get("year") + "-" + get("month") + "-" + get("day");
}

function dayLabel(key: string): string {
  const value = new Date(key + "T12:00:00+03:00");
  return new Intl.DateTimeFormat(currentI18nLanguage() === "ar" ? "ar-YE" : "en-GB", { timeZone: "Asia/Aden", day: "numeric", month: "short" }).format(value);
}

function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const paths: Record<string, string> = {
    bolt: "M13 2 4 14h7l-1 8 10-13h-7z",
    meter: "M12 3a9 9 0 1 0 9 9 9 9 0 0 0-9-9zm0 4v5l3.5 2",
    users: "M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20m7-9a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm7-6a4 4 0 0 1 0 7m4 8v-1.5a4 4 0 0 0-3-3.9",
    alert: "M12 3a6 6 0 0 0-6 6v3.2c0 .8-.3 1.5-.9 2.1L4 15.5v1h16v-1l-1.1-1.2a3 3 0 0 1-.9-2.1V9a6 6 0 0 0-6-6zm-2.2 16a2.3 2.3 0 0 0 4.4 0",
    arrow: "M5 12h14m-6-6 6 6-6 6",
    reading: "M4 5h16M4 12h16M4 19h16m-12-14v4m8 3v4",
    invoice: "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6m-6 4h6",
    cash: "M3 7h18v12H3zM3 10h18m-5 5h2",
    check: "m5 12 4 4L19 6",
    clock: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm0 5v4l3 2",
    chart: "M4 19V5m0 14h17M7 15l4-5 3 2 5-7",
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name] ?? paths.bolt} /></svg>;
}

function ConsumptionChart({ points, total }: { points: TrendPoint[]; total: number }) {
  const width = 700;
  const height = 190;
  const values = points.map((point) => point.value);
  const max = Math.max(1, ...values) * 1.18;
  const coords = points.map((point, index) => ({
    x: points.length < 2 ? width / 2 : 32 + index * ((width - 64) / (points.length - 1)),
    y: 151 - (point.value / max) * 116,
  }));
  const line = coords.map((point, index) => (index === 0 ? "M" : "L") + point.x.toFixed(1) + " " + point.y.toFixed(1)).join(" ");
  const area = coords.length ? line + " L " + coords[coords.length - 1].x + " 166 L " + coords[0].x + " 166 Z" : "";
  return (
    <section className="panel">
      <div className="panel-header">
        <div><div className="panel-title">{i18nText("منحنى الاستهلاك")}</div><div className="panel-subtitle">{i18nText("الاستهلاك المسجل خلال الأيام الظاهرة — وفق القراءات المحفوظة")}</div></div>
        <Link className="panel-link" to="/reports">{i18nText("التقارير")} <Icon name="arrow" size={13} /></Link>
      </div>
      <div className="chart-summary"><span className="chart-total">{fmtAmount(total.toString())}</span><span className="chart-unit">{i18nText("kWh مجموع القراءات المعروضة")}</span></div>
      {points.length ? <>
        <div className="chart-wrap">
          <svg className="chart-svg" viewBox="0 0 700 190" preserveAspectRatio="none" role="img" aria-label={i18nText("منحنى الاستهلاك اليومي")}>
            {[35, 75, 115, 155].map((y) => <line key={y} x1="25" y1={y} x2="685" y2={y} stroke="#EAF0EC" strokeDasharray="4 6" />)}
            <defs><linearGradient id="consumptionArea" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#4CB993" stopOpacity=".28" /><stop offset="100%" stopColor="#4CB993" stopOpacity="0" /></linearGradient></defs>
            <path d={area} fill="url(#consumptionArea)" />
            <path d={line} fill="none" stroke="#138B6D" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
            {coords.map((point, index) => <g key={points[index].key}>
              <circle cx={point.x} cy={point.y} r="6" fill="#FFFFFF" stroke="#138B6D" strokeWidth="2.5" />
              <circle cx={point.x} cy={point.y} r="2" fill="#138B6D" />
            </g>)}
          </svg>
        </div>
        <div className="chart-labels">{points.map((point) => <span key={point.key}>{point.label}</span>)}</div>
      </> : <div className="empty-state"><strong>{i18nText("لا توجد بيانات كافية للرسم")}</strong><span>{i18nText("ستظهر حركة الاستهلاك بعد وصول القراءات إلى النظام.")}</span></div>}
    </section>
  );
}

function NetworkHealth({ meters, now }: { meters: Meter[]; now: number }) {
  const regular = meters.filter((meter) => !meter.is_feeder_meter);
  const online = regular.filter((meter) => isMeterConnected(meter.last_seen_at, now));
  const offline = regular.length - online.length;
  const percent = regular.length ? Math.round((online.length / regular.length) * 100) : 0;
  const circumference = 2 * Math.PI * 42;
  const rows = [...regular].sort((a, b) => Number(isMeterConnected(b.last_seen_at, now)) - Number(isMeterConnected(a.last_seen_at, now))).slice(0, 4);
  return (
    <section className="panel">
      <div className="panel-header">
        <div><div className="panel-title">{i18nText("سلامة الاتصال")}</div><div className="panel-subtitle">{i18nText("حالة العدادات غير المغذية")}</div></div>
        <Link className="panel-link" to="/meters">{i18nText("كل العدادات")} <Icon name="arrow" size={13} /></Link>
      </div>
      <div className="health-summary">
        <div className="health-ring">
          <svg viewBox="0 0 100 100" aria-label={i18nText("نسبة الاتصال") + " " + percent + "%"}>
            <circle cx="50" cy="50" r="42" fill="none" stroke="#EAF0EC" strokeWidth="9" />
            <circle cx="50" cy="50" r="42" fill="none" stroke="#168D68" strokeWidth="9" strokeLinecap="round"
              strokeDasharray={circumference} strokeDashoffset={circumference * (1 - percent / 100)} />
          </svg>
          <div className="health-ring-center"><span className="health-ring-value">{percent}%</span><span className="health-ring-label">{i18nText("متصلة")}</span></div>
        </div>
        <div className="health-numbers">
          <div className="health-number"><span className="legend-dot" /> {i18nText("متصل")} <strong>{online.length}</strong></div>
          <div className="health-number"><span className="legend-dot offline" /> {i18nText("غير متصل")} <strong>{offline}</strong></div>
          <div className="health-number">{i18nText("إجمالي العدادات")} <strong>{regular.length}</strong></div>
        </div>
      </div>
      <div className="meter-mini-list">
        {rows.map((meter) => {
          const connected = isMeterConnected(meter.last_seen_at, now);
          return <div className="meter-mini-row" key={meter.meter_id}>
            <div><div className="meter-mini-name">{meter.meter_serial}</div><div className="meter-mini-time">{meter.last_seen_at ? i18nText("آخر ظهور:") + " " + fmtDateTimeAden(meter.last_seen_at) : i18nText("لم يرسل قراءة بعد")}</div></div>
            <span className={"online-state" + (connected ? "" : " offline")}><i className="status-dot" />{i18nText(connected ? "متصل" : "منقطع")}</span>
          </div>;
        })}
        {!rows.length && <div className="empty-state" style={{ minHeight: 78 }}>{i18nText("لا توجد عدادات مسجلة بعد")}</div>}
      </div>
      <div className="panel-subtitle" style={{ marginTop: 10 }}>{i18nText("يُعد العداد متصلًا عند ظهور قراءة خلال")} {CONNECTED_AFTER_SECONDS / 60} {i18nText("دقائق.")}</div>
    </section>
  );
}

function LatestReadings({ readings, serial }: { readings: Reading[]; serial: Record<string, string> }) {
  // G2: «آخر القراءات الواردة» — الاستقصاء كل 10 ثوانٍ مصدره useResourceList في الأعلى،
  // والوسم هنا يعلن المصدر بصدق: mqtt الآن من محاكٍ (SIM-*) وليس من عدادات ميدانية.
  const latest = latestReadings(readings);
  const mqttCount = readings.filter((reading) => readingSourceKind(reading.reading_source) === "mqtt").length;
  const manualCount = readings.filter((reading) => readingSourceKind(reading.reading_source) === "manual").length;
  return (
    <section className="panel" aria-live="polite">
      <div className="panel-header">
        <div><div className="panel-title">{i18nText("آخر القراءات الواردة")}</div><div className="panel-subtitle">{i18nText("تتحدث تلقائيًا كل 10 ثوانٍ — MQTT الحالية من محاكٍ (SIM-*) وليست عدادات ميدانية.")}</div></div>
        <Link className="panel-link" to="/readings">{i18nText("فتح سجل القراءات")} <Icon name="arrow" size={13} /></Link>
      </div>
      <div className="incoming-summary">
        <span className="source-pill">{i18nText("MQTT (محاكٍ)")}: {mqttCount}</span>
        <span className="source-pill manual">{i18nText("إدخال يدوي")}: {manualCount}</span>
        <span className="incoming-updated">{i18nText("الاستقصاء كل")} {LATEST_READINGS_POLL_MS / 1000} {i18nText("ثانية — بلا WebSocket")}</span>
      </div>
      {latest.length ? <div style={{ overflowX: "auto" }}>
        <table className="readings-table">
          <thead><tr><th>{i18nText("العداد")}</th><th>{i18nText("القراءة الحالية")}</th><th>{i18nText("الاستهلاك")}</th><th>{i18nText("المصدر")}</th><th>{i18nText("التوقيت (عدن)")}</th></tr></thead>
          <tbody>{latest.map((reading) => {
            const kind = readingSourceKind(reading.reading_source);
            return <tr key={reading.reading_id}>
              <td><span className="reading-meter">{serial[reading.meter_id] ?? "—"}</span></td>
              <td><span className="reading-number">{fmtAmount(reading.current_reading_kwh)}</span></td>
              <td><span className="reading-number">{fmtAmount(reading.consumed_kwh)}</span> {reading.is_exceptional && <span className="exception-pill">{i18nText("استثنائية")}</span>}</td>
              <td><span className={"source-pill" + (kind === "mqtt" ? "" : " manual")}>{i18nText(sourceLabel(reading.reading_source))}</span></td>
              <td><span className="reading-number">{fmtDateTimeAden(reading.recorded_at)}</span></td>
            </tr>;
          })}</tbody>
        </table>
      </div> : <div className="empty-state"><strong>{i18nText("لا توجد قراءات بعد")}</strong><span>{i18nText("يمكنك إدخال قراءة يدوية أو تشغيل محاكي العدادات لبدء العرض.")}</span><Link className="panel-link" to="/readings">{i18nText("إدخال قراءة")} <Icon name="arrow" size={13} /></Link></div>}
    </section>
  );
}

function AlertsPanel({ alerts, serial }: { alerts: AlertRow[]; serial: Record<string, string> }) {
  const open = alerts.filter((alert) => !alert.is_resolved)
    .sort((a, b) => (a.severity === "high" ? -1 : 1) - (b.severity === "high" ? -1 : 1) || Date.parse(b.created_at ?? "0") - Date.parse(a.created_at ?? "0"))
    .slice(0, 4);
  return (
    <section className="panel">
      <div className="panel-header">
        <div><div className="panel-title">{i18nText("مركز التنبيهات")}</div><div className="panel-subtitle">{i18nText("الأحداث التي تحتاج انتباه فريق التشغيل")}</div></div>
        <Link className="panel-link" to="/alerts">{i18nText("عرض الكل")} <Icon name="arrow" size={13} /></Link>
      </div>
      {open.length ? <div className="alert-mini-list">
        {open.map((alert) => <div className="alert-mini" key={alert.alert_id}>
          <div className={"alert-mini-mark" + (alert.severity === "medium" ? " medium" : "")}><Icon name="alert" size={15} /></div>
          <div style={{ minWidth: 0, flex: 1 }}>
            <div className="alert-mini-title">{i18nText(ALERT_LABELS[alert.alert_type] ?? alert.alert_type)}</div>
            <div className="alert-mini-copy">{serial[alert.meter_id] ?? i18nText("عداد غير محدد")} · {alert.message}</div>
          </div>
          <span className={"severity-pill" + (alert.severity === "medium" ? " medium" : "")}>{i18nText(alert.severity === "high" ? "عالي" : alert.severity === "medium" ? "متوسط" : "منخفض")}</span>
        </div>)}
      </div> : <div className="empty-state"><strong>{i18nText("كل شيء هادئ")}</strong><span>{i18nText("لا توجد تنبيهات مفتوحة على العدادات حاليًا.")}</span></div>}
    </section>
  );
}

function InvoiceStatusPanel({ summary }: { summary: Summary }) {
  const entries = ["issued", "partially_paid", "paid", "overdue", "void"].map((key) => ({
    key, label: i18nText(INVOICE_LABELS[key]), count: summary.invoices_by_status[key]?.count ?? 0,
  }));
  const total = entries.reduce((sum, item) => sum + item.count, 0);
  const tones: Record<string, string> = { issued: "#4C82A6", partially_paid: "#D49A3D", paid: "#16845B", overdue: "#C84B4B", void: "#A0ADA6" };
  return (
    <section className="panel">
      <div className="panel-header">
        <div><div className="panel-title">{i18nText("دورة الفوترة")}</div><div className="panel-subtitle">{i18nText("توزيع الفواتير حسب حالتها الحالية")}</div></div>
        <Link className="panel-link" to="/invoices">{i18nText("الفواتير")} <Icon name="arrow" size={13} /></Link>
      </div>
      {total ? <>
        <div style={{ display: "flex", height: 9, gap: 3, overflow: "hidden", borderRadius: 20, background: "#EEF2EF", marginBottom: 17 }}>
          {entries.map((item) => item.count ? <span key={item.key} style={{ width: (item.count / total * 100) + "%", background: tones[item.key], borderRadius: 20 }} /> : null)}
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "13px 10px" }}>
          {entries.map((item) => <div key={item.key} style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ width: 8, height: 8, flex: "0 0 auto", borderRadius: 10, background: tones[item.key] }} />
            <div style={{ minWidth: 0 }}><div style={{ color: "#84938B", fontSize: 10 }}>{item.label}</div><strong style={{ color: "#29483B", fontSize: 15, fontVariantNumeric: "tabular-nums" }}>{item.count}</strong></div>
          </div>)}
        </div>
      </> : <div className="empty-state"><strong>{i18nText("لا توجد فواتير بعد")}</strong><span>{i18nText("ستظهر هنا حالة الفواتير بعد بدء دورة الفوترة.")}</span></div>}
      <div style={{ display: "flex", justifyContent: "space-between", paddingTop: 14, marginTop: 14, borderTop: "1px solid #EEF2EF", color: "#83928A", fontSize: 10 }}>
        <span>{i18nText("إجمالي الفواتير")}</span><strong style={{ color: "#244438", fontSize: 14 }}>{total}</strong>
      </div>
    </section>
  );
}

export default function Dashboard() {
  const { me } = useAuth();
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [now, setNow] = useState(Date.now());
  const meters = useResourceList<Meter>("/api/v1/meters/?limit=200", POLL_MS);
  const readings = useResourceList<Reading>("/api/v1/readings/?limit=200", LATEST_READINGS_POLL_MS); // G2: كل 10 ثوانٍ
  const alerts = useResourceList<AlertRow>("/api/v1/alerts/?limit=200", POLL_MS);

  async function loadSummary() {
    try {
      const result = await api<Summary>("/api/v1/reports/summary");
      setData(result);
      setError("");
      setNow(Date.now());
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  useEffect(() => {
    void loadSummary();
    const id = window.setInterval(() => { if (!document.hidden) void loadSummary(); }, POLL_MS);
    return () => window.clearInterval(id);
  }, []);

  const serial = useMemo(() => Object.fromEntries(meters.rows.map((meter) => [meter.meter_id, meter.meter_serial])), [meters.rows]);
  const regularMeters = meters.rows.filter((meter) => !meter.is_feeder_meter);
  const online = regularMeters.filter((meter) => isMeterConnected(meter.last_seen_at, now)).length;
  const openAlerts = alerts.rows.filter((alert) => !alert.is_resolved);
  const trend = useMemo(() => {
    const grouped = new Map<string, number>();
    readings.rows.forEach((reading) => {
      if (!reading.recorded_at) return;
      const key = dateKey(reading.recorded_at);
      grouped.set(key, (grouped.get(key) ?? 0) + Number(reading.consumed_kwh || 0));
    });
    return [...grouped.entries()].sort((a, b) => a[0].localeCompare(b[0])).slice(-7)
      .map(([key, value]) => ({ key, label: dayLabel(key), value }));
  }, [readings.rows]);
  const chartTotal = trend.reduce((sum, item) => sum + item.value, 0);
  const invoiceCount = data ? Object.values(data.invoices_by_status).reduce((sum, item) => sum + item.count, 0) : 0;
  const invoiceOutstanding = data?.invoices_by_status.overdue?.count ?? 0;
  const canRead = hasPermission(me, "readings.view");
  const canInvoice = hasPermission(me, "invoices.view");
  const canPay = hasPermission(me, "payments.view");

  if (!data && !error) return <div className="empty-state"><strong>{i18nText("نجهّز مركز التشغيل")}</strong><span>{i18nText("نجمع حالة الشبكة والقراءات والفواتير...")}</span></div>;

  return (
    <div className="dashboard-stack">
      <div className="dashboard-welcome">
        <div>
          <div className="dashboard-eyebrow"><span className="status-dot" style={{ background: "#16845B", boxShadow: "0 0 0 4px rgba(22,132,91,.10)" }} /> {i18nText("مركز مراقبة وإدارة شبكة الكهرباء")}</div>
          <h1 className="dashboard-title">{i18nText("صباح التشغيل،")} {me?.full_name?.split(" ")[0] ?? i18nText("مرحبًا")}</h1>
          <div className="dashboard-description">{i18nText("صورة تشغيلية موحدة للعدادات والقراءات والفوترة والتنبيهات في محطة إب.")}</div>
        </div>
        <div className="dashboard-date"><Icon name="clock" size={15} />{i18nText("تحديث تلقائي كل")} {POLL_MS / 1000} {i18nText("ثانية")}</div>
      </div>

      <section className="dashboard-hero">
        <div className="hero-copy">
          <div className="hero-kicker"><span className="status-dot" /> {i18nText("بيئة محاكاة وتجهيز ميداني")}</div>
          <h2 className="hero-title">{i18nText("شبكتك الكهربائية، من القراءة إلى الفاتورة.")}</h2>
          <div className="hero-text">{i18nText("نعمل حاليًا على اختبار دورة النظام باستخدام بيانات المحاكاة والقراءات التجريبية. ستتحول قناة الاستقبال إلى العدادات الميدانية عند اكتمال تركيبها وربطها.")}</div>
          <div className="hero-actions">
            {canRead && <Link className="hero-action" to="/readings">{i18nText("إدارة القراءات")} <Icon name="arrow" size={14} /></Link>}
            {canInvoice && <Link className="hero-action secondary" to="/invoices">{i18nText("متابعة الفواتير")}</Link>}
          </div>
        </div>
        <div className="hero-side">
          <div className="hero-side-label">{i18nText("العدادات المتصلة حاليًا")}</div>
          <div className="hero-side-value">{online} <span style={{ color: "#A7C3B4", fontSize: 12, fontWeight: 550 }}>/ {regularMeters.length}</span></div>
          <div className="hero-side-note">{i18nText("يتم التحديث تلقائيًا كل")} {POLL_MS / 1000} {i18nText("ثانية")}</div>
          <div className="hero-side-divider" />
          <div style={{ display: "flex", justifyContent: "space-between", color: "#BED0C7", fontSize: 10 }}>
            <span>{i18nText("التنبيهات المفتوحة")}</span><strong style={{ color: openAlerts.length ? "#FFD28B" : "#B9EF75", fontSize: 15 }}>{openAlerts.length}</strong>
          </div>
        </div>
      </section>

      {error && <Alert severity="warning" action={<Button color="inherit" size="small" onClick={() => void loadSummary()}>{i18nText("إعادة المحاولة")}</Button>}>{error}</Alert>}

      <div className="metric-grid">
        <article className="metric-card">
          <div><div className="metric-label">{i18nText("إجمالي الاستهلاك")}</div><div className="metric-value">{fmtAmount(data?.consumed_kwh ?? "0")}</div><div className="metric-foot"><span>kWh</span><span>{i18nText("من القراءات المسجلة")}</span></div></div>
          <div className="metric-icon green"><Icon name="bolt" size={20} /></div>
        </article>
        <article className="metric-card">
          <div><div className="metric-label">{i18nText("العدادات المتصلة")}</div><div className="metric-value">{online}<span style={{ color: "#A0ADA6", fontSize: 15, fontWeight: 650 }}> / {regularMeters.length}</span></div><div className="metric-foot"><span className="legend-dot" />{regularMeters.length ? Math.round(online / regularMeters.length * 100) + "% من العدادات" : "لا توجد عدادات"}</div></div>
          <div className="metric-icon lime"><Icon name="meter" size={20} /></div>
        </article>
        <article className="metric-card">
          <div><div className="metric-label">{i18nText("المشتركون")}</div><div className="metric-value">{data?.subscribers ?? 0}</div><div className="metric-foot">{i18nText("ملفات المشتركين المسجلة")}</div></div>
          <div className="metric-icon green"><Icon name="users" size={20} /></div>
        </article>
        <article className="metric-card">
          <div><div className="metric-label">{i18nText("التنبيهات المفتوحة")}</div><div className="metric-value" style={{ color: openAlerts.length ? "#C84B4B" : "#17362B" }}>{data?.open_alerts ?? 0}</div><div className="metric-foot">{data?.open_issues ?? 0} أعطال · {data?.open_complaints ?? 0} شكاوى مفتوحة</div></div>
          <div className="metric-icon red"><Icon name="alert" size={20} /></div>
        </article>
      </div>

      <div className="dashboard-grid">
        <ConsumptionChart points={trend} total={chartTotal} />
        <NetworkHealth meters={meters.rows} now={now} />
      </div>

      <div className="dashboard-grid-bottom">
        <LatestReadings readings={readings.rows} serial={serial} />
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <AlertsPanel alerts={alerts.rows} serial={serial} />
          {data && <InvoiceStatusPanel summary={data} />}
        </div>
      </div>

      <section>
        <div className="panel-header" style={{ marginBottom: 10 }}>
          <div><div className="panel-title">{i18nText("سير العمل الرئيسي")}</div><div className="panel-subtitle">{i18nText("من قراءة الاستهلاك إلى إغلاق الدورة المالية")}</div></div>
          {canPay && <Link className="panel-link" to="/payments">{i18nText("التحصيل والإيصالات")} <Icon name="arrow" size={13} /></Link>}
        </div>
        <div className="workflow-strip">
          <div className="workflow-step"><div className="workflow-icon"><Icon name="reading" size={18} /></div><div><div className="workflow-title">{i18nText("01 — تسجيل القراءة")}</div><div className="workflow-copy">{i18nText("MQTT أو إدخال يدوي")}</div></div></div>
          <div className="workflow-step"><div className="workflow-icon"><Icon name="invoice" size={18} /></div><div><div className="workflow-title">{i18nText("02 — احتساب الفاتورة")}</div><div className="workflow-copy">{i18nText("تعرفة وشرائح واستهلاك")}</div></div></div>
          <div className="workflow-step"><div className="workflow-icon"><Icon name="cash" size={18} /></div><div><div className="workflow-title">{i18nText("03 — التحصيل والإيصال")}</div><div className="workflow-copy">{i18nText("دفعة موثقة ورقم سند متسلسل")}</div></div></div>
        </div>
      </section>
      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, color: "#97A49D", fontSize: 10 }}>
        <span>{i18nText("آخر تحديث تلقائي:")} {readings.updatedAt ? fmtDateTimeAden(new Date(readings.updatedAt).toISOString()) : i18nText("جارٍ التحديث")}</span>
        <span>{i18nText("عدادات:")} {meters.rows.length} · {i18nText("قراءات محملة:")} {readings.rows.length} · {i18nText("فواتير:")} {invoiceCount} · {i18nText("متأخرة:")} {invoiceOutstanding}</span>
      </div>
    </div>
  );
}
