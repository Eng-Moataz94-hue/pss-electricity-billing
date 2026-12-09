// التقارير والرسوم (6-A): أرقام حقيقية من /reports/details. رسوم SVG بلا مكتبة (القرار في 03_DECISIONS.md).
import { Alert, Button, Card, CardContent, Grid, MenuItem, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { downloadCsv } from "../lib/csv";
import { fmtAmount, fmtRiyal } from "../lib/day4";
import { currentI18nLanguage, i18nText } from "../i18n";
import { useResourceList } from "../lib/useResourceList";
import { colors } from "../design/tokens";
import { alertSummaryRows, boxRows, collectionRateText } from "../lib/reportExtras";

interface Details {
  consumption_by_day: { day: string; kwh: string }[];
  consumption_by_period: { period: string; kwh: string }[];
  revenue: { due: string; collected: string; outstanding: string };
  overdue_invoices: { invoice_number: string; remaining: string; due_date: string }[];
  complaints_by_status: Record<string, number>;
  issues_by_status: Record<string, number>;
  top_consumers: { subscriber_code: string; full_name: string; kwh: string }[];
  // G5: إضافات التقارير
  collection_rate: string | null;
  consumption_by_box: { box_code: string; neighborhood: string | null; kwh: string }[];
  alerts_summary: { by_type: Record<string, { open: number; resolved: number }>; totals: { open: number; resolved: number } };
}
interface Period { period_id: string; period_code: string }
// تسلسل فئات من لوحة «غرفة التشغيل» (عناصر رسومية كبيرة، لذا يسمح بلون المؤشر).
const COLORS = [colors.brand, colors.success, colors.warning, colors.danger, colors.info, colors.textSecondary];
const AXIS = colors.borderStrong;

function LineChart({ data }: { data: { label: string; v: number }[] }) {
  if (data.length === 0) return <Typography>{i18nText("لا توجد بيانات")}</Typography>;
  const W = 520, H = 200, P = 32, max = Math.max(...data.map((d) => d.v), 1);
  const x = (i: number) => P + (data.length === 1 ? (W - 2 * P) / 2 : (i * (W - 2 * P)) / (data.length - 1));
  const y = (v: number) => H - P - (v / max) * (H - 2 * P);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={i18nText("الاستهلاك اليومي")} style={{ direction: "ltr" }}>
      <line x1={P} y1={H - P} x2={W - P} y2={H - P} stroke={AXIS} /><line x1={P} y1={P} x2={P} y2={H - P} stroke={AXIS} />
      <text x={4} y={P + 4} fontSize="10">{fmtAmount(max)}</text><text x={4} y={H - P} fontSize="10">0</text>
      <polyline fill="none" stroke={colors.brand} strokeWidth="2" points={data.map((d, i) => `${x(i)},${y(d.v)}`).join(" ")} />
      {data.map((d, i) => <g key={d.label}><circle cx={x(i)} cy={y(d.v)} r="3.5" fill={colors.brand} /><text x={x(i)} y={H - 10} fontSize="9" textAnchor="middle">{d.label.slice(5)}</text></g>)}
    </svg>
  );
}
function Bars({ items }: { items: { label: string; v: number; money: string; c?: string }[] }) {
  const max = Math.max(...items.map((i) => i.v), 1), W = 520, H = 200, P = 32, bw = 70;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={i18nText("الإيرادات مقابل المستحق")} style={{ direction: "ltr" }}>
      <line x1={P} y1={H - P} x2={W - P} y2={H - P} stroke={AXIS} />
      {items.map((it, i) => {
        const h = (it.v / max) * (H - 2 * P), x = P + 40 + i * ((W - 2 * P - 80) / items.length) + 20;
        return <g key={it.label}><rect x={x} y={H - P - h} width={bw} height={Math.max(h, 1)} fill={it.c ?? COLORS[i % COLORS.length]} /><text x={x + bw / 2} y={H - P - h - 4} fontSize="10" textAnchor="middle">{it.money}</text><text x={x + bw / 2} y={H - 10} fontSize="10" textAnchor="middle">{it.label}</text></g>;
      })}
    </svg>
  );
}
function Pie({ data }: { data: Record<string, number> }) {
  const entries = Object.entries(data), total = entries.reduce((s, [, n]) => s + n, 0);
  if (total === 0) return <Typography>{i18nText("لا توجد بيانات")}</Typography>;
  let acc = 0; const R = 70, C = 90;
  return (
    <div className="flex items-center gap-4">
      <svg viewBox="0 0 180 180" width="180" role="img" aria-label={i18nText("حالات الشكاوى")}>
        {entries.map(([k, n], i) => {
          const a0 = (acc / total) * 2 * Math.PI, a1 = ((acc + n) / total) * 2 * Math.PI; acc += n;
          const big = a1 - a0 > Math.PI ? 1 : 0;
          if (entries.length === 1) return <circle key={k} cx={C} cy={C} r={R} fill={COLORS[i]} />;
          return <path key={k} fill={COLORS[i % COLORS.length]} d={`M${C},${C} L${C + R * Math.sin(a0)},${C - R * Math.cos(a0)} A${R},${R} 0 ${big} 1 ${C + R * Math.sin(a1)},${C - R * Math.cos(a1)} Z`} />;
        })}
      </svg>
      <div>{entries.map(([k, n], i) => <div key={k}><span style={{ display: "inline-block", width: 10, height: 10, background: COLORS[i % COLORS.length], marginInlineEnd: 6 }} />{i18nText(k)}: {n}</div>)}</div>
    </div>
  );
}

export default function ReportsPage() {
  const periods = useResourceList<Period>("/api/v1/billing-periods/?limit=200");
  const [periodId, setPeriodId] = useState("");
  const [data, setData] = useState<Details | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    setData(null);
    api<Details>(`/api/v1/reports/details${periodId ? `?period_id=${periodId}` : ""}`).then((d) => { setData(d); setError(""); }).catch((e: Error) => setError(e.message));
  }, [periodId]);
  if (error) return <Alert severity="warning">{error}</Alert>;
  if (!data) return <Typography>{i18nText("جارٍ التحميل...")}</Typography>;
  const r = data.revenue;
  const dailyTotal = data.consumption_by_day.reduce((sum, point) => sum + (Number(point.kwh) || 0), 0);
  const overdueCount = data.overdue_invoices.length;
  const complaintTotal = Object.values(data.complaints_by_status).reduce((sum, count) => sum + count, 0);
  const issueTotal = Object.values(data.issues_by_status).reduce((sum, count) => sum + count, 0);
  return (
    <div className="report-stack">
      <div className="page-heading">
        <div><h1>{i18nText("مركز التقارير والتحليل")}</h1><div className="page-subtitle">{i18nText("مؤشرات الاستهلاك والإيرادات والتذاكر التشغيلية، مستخرجة من بيانات النظام.")}</div></div>
        <div className="page-actions">
          <TextField select size="small" label={i18nText("الفترة")} value={periodId} onChange={(e) => setPeriodId(e.target.value)} sx={{ minWidth: 160 }}>
            <MenuItem value="">{i18nText("كل الفترات")}</MenuItem>{periods.rows.map((p) => <MenuItem key={p.period_id} value={p.period_id}>{p.period_code}</MenuItem>)}
          </TextField>
          <Button variant="outlined" onClick={() => downloadCsv("top-consumers.csv", ["الكود", "الاسم", "kWh"], data.top_consumers.map((t) => [t.subscriber_code, t.full_name, t.kwh]))}>{i18nText("تصدير CSV")}</Button>
          <Button variant="outlined" onClick={() => window.print()}>{i18nText("طباعة / PDF")}</Button>
        </div>
      </div>
      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("الاستهلاك اليومي المعروض")}</span><strong>{fmtAmount(dailyTotal.toString())} <small>kWh</small></strong><span className="module-metric-note">{i18nText("مجموع نقاط الرسم للفترة المختارة")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("الإيرادات المحصلة")}</span><strong className="module-tone-success">{fmtRiyal(r.collected)}</strong><span className="module-metric-note">{i18nText("المبالغ الموزعة على الفواتير")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("المبالغ المستحقة")}</span><strong>{fmtRiyal(r.due)}</strong><span className="module-metric-note">{i18nText("إجمالي الفواتير غير الملغاة")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("نسبة التحصيل")}</span><strong className="module-tone-success">{collectionRateText(data.collection_rate)}</strong><span className="module-metric-note">{i18nText("المحصّل ÷ المستحق — نص عشري من الخادم")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("متأخرات / تذاكر")}</span><strong className={overdueCount ? "module-tone-warning" : ""}>{overdueCount} / {complaintTotal + issueTotal}</strong><span className="module-metric-note">{complaintTotal} شكوى · {issueTotal} بلاغ فني</span></article>
      </div>
      <Grid container spacing={2} className="report-chart-grid">
        <Grid item xs={12} md={6}><Card><CardContent><Typography variant="subtitle1">{i18nText("الاستهلاك اليومي (kWh، توقيت عدن)")}</Typography>
          <LineChart data={data.consumption_by_day.map((d) => ({ label: d.day, v: Number(d.kwh) }))} /></CardContent></Card></Grid>
        <Grid item xs={12} md={6}><Card><CardContent><Typography variant="subtitle1">{i18nText("الإيرادات المحصّلة مقابل المستحقة")}</Typography>
          <Bars items={[{ label: i18nText("المستحق"), v: Number(r.due), money: fmtAmount(r.due), c: colors.info }, { label: i18nText("المحصّل"), v: Number(r.collected), money: fmtAmount(r.collected), c: colors.success }, { label: i18nText("المتأخر"), v: Number(r.outstanding), money: fmtAmount(r.outstanding), c: colors.danger }]} /></CardContent></Card></Grid>
        <Grid item xs={12} md={6}><Card><CardContent><Typography variant="subtitle1">{i18nText("الشكاوى حسب الحالة")}</Typography><Pie data={data.complaints_by_status} /></CardContent></Card></Grid>
        <Grid item xs={12} md={6}><Card><CardContent><Typography variant="subtitle1">{i18nText("الأعطال حسب الحالة")}</Typography><Pie data={data.issues_by_status} /></CardContent></Card></Grid>
      </Grid>
      <Typography variant="h6" sx={{ mt: 3, mb: 1 }}>{i18nText("أعلى المشتركين استهلاكًا")}</Typography>
      <TableContainer component={Paper}><Table size="small">
        <TableHead><TableRow><TableCell>{i18nText("الكود")}</TableCell><TableCell>{i18nText("الاسم")}</TableCell><TableCell>kWh</TableCell></TableRow></TableHead>
        <TableBody>{data.top_consumers.map((t) => <TableRow key={t.subscriber_code}><TableCell dir="ltr" style={{ textAlign: "right" }}>{t.subscriber_code}</TableCell><TableCell>{t.full_name}</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(t.kwh)}</TableCell></TableRow>)}</TableBody>
      </Table></TableContainer>
      <Typography variant="h6" sx={{ mt: 3, mb: 1 }}>{i18nText("متأخرات الفواتير (حتى تاريخ اليوم)")}</Typography>
      <TableContainer component={Paper}><Table size="small">
        <TableHead><TableRow><TableCell>{i18nText("الفاتورة")}</TableCell><TableCell>{i18nText("المتبقي")}</TableCell><TableCell>{i18nText("الاستحقاق")}</TableCell></TableRow></TableHead>
        <TableBody>
          {data.overdue_invoices.map((o) => <TableRow key={o.invoice_number}><TableCell dir="ltr" style={{ textAlign: "right" }}>{o.invoice_number}</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(o.remaining)}</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>{o.due_date}</TableCell></TableRow>)}
          {data.overdue_invoices.length === 0 && <TableRow><TableCell colSpan={3}>{i18nText("لا متأخرات")}</TableCell></TableRow>}
        </TableBody>
      </Table></TableContainer>

      <Typography variant="h6" sx={{ mt: 3, mb: 1 }}>{i18nText("الاستهلاك حسب صندوق التوزيع")}</Typography>
      <TableContainer component={Paper}><Table size="small">
        <TableHead><TableRow><TableCell>{i18nText("الصندوق")}</TableCell><TableCell>{i18nText("الحي")}</TableCell><TableCell>kWh</TableCell></TableRow></TableHead>
        <TableBody>
          {boxRows(data.consumption_by_box).map((row) => (
            <TableRow key={row.code}><TableCell dir="ltr" style={{ textAlign: "right" }}>{row.code}</TableCell><TableCell>{i18nText(row.neighborhood)}</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(row.kwh)}</TableCell></TableRow>
          ))}
          {data.consumption_by_box.length === 0 && <TableRow><TableCell colSpan={3}>{i18nText("لا توجد قراءات مرتبطة بصناديق بعد")}</TableCell></TableRow>}
        </TableBody>
      </Table></TableContainer>

      <Typography variant="h6" sx={{ mt: 3, mb: 1 }}>{i18nText("ملخص التنبيهات حسب النوع والحالة")}</Typography>
      <TableContainer component={Paper}><Table size="small">
        <TableHead><TableRow><TableCell>{i18nText("النوع")}</TableCell><TableCell>{i18nText("مفتوحة")}</TableCell><TableCell>{i18nText("محلولة")}</TableCell><TableCell>{i18nText("الإجمالي")}</TableCell></TableRow></TableHead>
        <TableBody>
          {alertSummaryRows(data.alerts_summary).map((row) => (
            <TableRow key={row.key}><TableCell>{i18nText(row.label)}</TableCell>
              <TableCell dir="ltr" style={{ textAlign: "right" }}>{row.open}</TableCell>
              <TableCell dir="ltr" style={{ textAlign: "right" }}>{row.resolved}</TableCell>
              <TableCell dir="ltr" style={{ textAlign: "right" }}>{row.total}</TableCell></TableRow>
          ))}
          <TableRow><TableCell><strong>{i18nText("الإجمالي")}</strong></TableCell>
            <TableCell dir="ltr" style={{ textAlign: "right" }}><strong>{data.alerts_summary.totals.open}</strong></TableCell>
            <TableCell dir="ltr" style={{ textAlign: "right" }}><strong>{data.alerts_summary.totals.resolved}</strong></TableCell>
            <TableCell dir="ltr" style={{ textAlign: "right" }}><strong>{data.alerts_summary.totals.open + data.alerts_summary.totals.resolved}</strong></TableCell></TableRow>
          {Object.keys(data.alerts_summary.by_type).length === 0 && <TableRow><TableCell colSpan={4}>{i18nText("لا توجد تنبيهات مسجلة")}</TableCell></TableRow>}
        </TableBody>
      </Table></TableContainer>
    </div>
  );
}
