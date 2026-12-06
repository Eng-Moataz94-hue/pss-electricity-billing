import { i18nText } from "../i18n";
// نماذج أولية لعناصر التوقيع (بوابة D4) — كلها ببيانات حية من القاعدة، SVG/CSS فقط.
import { Paper, Typography } from "@mui/material";
import { useEffect, useMemo, useState } from "react";
import { api } from "../lib/api";
import { colors } from "../design/tokens";

type Station = { station_id: string; station_code: string; station_name: string };
type Area = { area_id: string; station_id: string; area_name: string };
type Box = { box_id: string; station_id: string; area_id: string | null; box_code: string };
type Meter = { meter_id: string; station_id: string; box_id: string | null; meter_serial: string; last_seen_at: string | null };
type AlertRow = { alert_id: string; meter_id: string; alert_type: string; severity: string; message: string; is_resolved: boolean | null; resolved_at: string | null; created_at: string | null };
type Reading = { reading_id: string; meter_id: string; recorded_at: string | null; current_reading_kwh: string; consumed_kwh: string | null };
type Invoice = { invoice_id: string; status: string | null; total_amount: string; paid_amount?: string | null; slabs_breakdown?: { slab_order: number; from_kwh: string; to_kwh: string | null; kwh: string; price_per_kwh: string; amount: string }[] };
type Payment = { payment_id: string; amount_paid: string; paid_at: string | null };

function useData<T>(fn: () => Promise<T>, deps: unknown[] = []): T | null {
  const [v, setV] = useState<T | null>(null);
  useEffect(() => { fn().then(setV).catch(() => setV(null)); }, deps);
  return v;
}

const STATUS_COLOR = { ok: colors.success, silent: colors.warningText, alert: colors.danger };

function Section({ title, note, children }: { title: string; note: string; children: React.ReactNode }) {
  return (
    <Paper sx={{ p: 2, mb: 2 }} data-proto={title}>
      <Typography variant="h3" sx={{ mb: 0.5 }}>{title}</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>{note}</Typography>
      {children}
    </Paper>
  );
}

// 1) خريطة الشبكة: محطة ← مناطق ← صناديق ← عدادات بلون الحالة
function NetworkTopology({ stations, areas, boxes, meters, alerts }: { stations: Station[]; areas: Area[]; boxes: Box[]; meters: Meter[]; alerts: AlertRow[] }) {
  const openAlertMeters = new Set(alerts.filter((a) => !a.is_resolved).map((a) => a.meter_id));
  const meterColor = (m: Meter) => openAlertMeters.has(m.meter_id) ? STATUS_COLOR.alert
    : (m.last_seen_at && Date.now() - new Date(m.last_seen_at).getTime() < 15 * 60_000 ? STATUS_COLOR.ok : STATUS_COLOR.silent);
  const nodes: { id: string; label: string; depth: number; color?: string }[] = [];
  stations.forEach((s) => {
    nodes.push({ id: s.station_id, label: `${s.station_code} · ${s.station_name}`, depth: 0 });
    areas.filter((a) => a.station_id === s.station_id).forEach((a) => {
      nodes.push({ id: a.area_id, label: a.area_name, depth: 1 });
      boxes.filter((b) => b.area_id === a.area_id).forEach((b) => {
        nodes.push({ id: b.box_id, label: b.box_code, depth: 2 });
        meters.filter((m) => m.box_id === b.box_id).forEach((m) => nodes.push({ id: m.meter_id, label: m.meter_serial, depth: 3, color: meterColor(m) }));
      });
    });
    meters.filter((m) => m.station_id === s.station_id && !m.box_id).forEach((m) => nodes.push({ id: m.meter_id, label: m.meter_serial, depth: 1, color: meterColor(m) }));
  });
  return (
    <svg viewBox={`0 0 640 ${nodes.length * 30 + 16}`} width="100%" role="img" aria-label={i18nText("خريطة الشبكة")}>
      {nodes.map((n, i) => (
        <g key={n.id} transform={`translate(${600 - n.depth * 130}, ${i * 30 + 16})`}>
          {n.depth > 0 && <line x1={110} y1={-14} x2={130} y2={0} stroke={colors.border} />}
          <circle r={6} fill={n.color ?? colors.brand} />
          <text direction="ltr" unicode-bidi="plaintext" x={-14} y={4} textAnchor="end" fontSize={12} fill={colors.text}>{n.label}</text>
        </g>
      ))}
    </svg>
  );
}

// 2) شريط الشرائح في الفاتورة
function SlabStackBar({ inv }: { inv: Invoice }) {
  const slabs = inv.slabs_breakdown ?? [];
  const total = slabs.reduce((s, x) => s + Number(x.amount), 0) || 1;
  const palette = [colors.brand, colors.info, colors.success, colors.warning];
  let acc = 0;
  return (
    <div>
      <svg viewBox="0 0 640 64" width="100%" role="img" aria-label={i18nText("توزيع الشرائح")}>
        {slabs.map((s, i) => {
          const w = (Number(s.amount) / total) * 620;
          const x = 630 - acc - w; acc += w;
          return (
            <g key={s.slab_order}>
              <rect x={x} y={8} width={w} height={28} rx={4} fill={palette[i % palette.length]} />
              {w > 60 && <text direction="ltr" unicode-bidi="plaintext" x={x + w / 2} y={26} textAnchor="middle" fontSize={11} fill="#fff">{`${Number(s.kwh)} kWh`}</text>}
              <text direction="ltr" unicode-bidi="plaintext" x={x + w / 2} y={54} textAnchor="middle" fontSize={10} fill={colors.textSecondary}>{`شريحة ${s.slab_order} · ${Number(s.amount).toFixed(2)} ر`}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

// 3) نبض العداد: Sparkline لآخر القراءات
function MeterPulse({ meters, readings }: { meters: Meter[]; readings: Reading[] }) {
  const byMeter = useMemo(() => {
    const g = new Map<string, Reading[]>();
    readings.forEach((r) => { const a = g.get(r.meter_id) ?? []; a.push(r); g.set(r.meter_id, a); });
    g.forEach((a) => a.sort((x, y) => String(x.recorded_at).localeCompare(String(y.recorded_at))));
    return g;
  }, [readings]);
  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: 12 }}>
      {meters.map((m) => {
        const rs = (byMeter.get(m.meter_id) ?? []).slice(-20);
        const vals = rs.map((r) => Number(r.consumed_kwh ?? 0));
        const max = Math.max(...vals, 1);
        const pts = vals.map((v, i) => `${(i / Math.max(vals.length - 1, 1)) * 200},${34 - (v / max) * 30}`).join(" ");
        const silent = !m.last_seen_at || Date.now() - new Date(m.last_seen_at).getTime() >= 15 * 60_000;
        return (
          <Paper key={m.meter_id} variant="outlined" sx={{ p: 1 }}>
            <Typography variant="caption" component="div">{m.meter_serial} <span style={{ color: silent ? STATUS_COLOR.silent : STATUS_COLOR.ok }}>●</span></Typography>
            <svg viewBox="0 0 200 40" width="100%" role="img" aria-label={`نبض ${m.meter_serial}`}>
              <polyline points={pts} fill="none" stroke={colors.brand} strokeWidth={1.5} />
            </svg>
            <Typography variant="caption" color="text.secondary" component="div">{rs.length ? `آخر قراءة: ${rs[rs.length - 1].current_reading_kwh} kWh` : "لا قراءات"}</Typography>
          </Paper>
        );
      })}
    </div>
  );
}

// 4) الخط الزمني للإنذار
function AlertTimeline({ alerts }: { alerts: AlertRow[] }) {
  const a = alerts.find((x) => x.is_resolved) ?? alerts[0];
  if (!a) return <Typography variant="body2">{i18nText("لا إنذارات")}</Typography>;
  const steps = [
    { t: a.created_at, label: "نشأ الإنذار", c: colors.danger },
    { t: a.created_at, label: "أُرسل إشعار داخلي", c: colors.info },
    { t: a.resolved_at, label: a.is_resolved ? "حُلّ الإنذار" : "لم يُحل بعد", c: a.is_resolved ? colors.success : colors.warningText },
  ];
  return (
    <svg viewBox="0 0 640 120" width="100%" role="img" aria-label={i18nText("خط زمني للإنذار")}>
      <line x1={600} y1={18} x2={600} y2={102} stroke={colors.border} strokeWidth={2} />
      {steps.map((s, i) => (
        <g key={i} transform={`translate(600, ${18 + i * 42})`}>
          <circle r={6} fill={s.c} />
          <text direction="ltr" unicode-bidi="plaintext" x={-16} y={4} textAnchor="end" fontSize={12} fill={colors.text}>{s.label}</text>
          <text x={-180} y={4} textAnchor="end" fontSize={10} fill={colors.textSecondary} direction="ltr">{s.t ? new Date(s.t).toLocaleString("ar-YE", { timeZone: "Asia/Aden" }) : "—"}</text>
        </g>
      ))}
    </svg>
  );
}

// 5) شريط حالة التحصيل
function CollectionBar({ invoices, payments }: { invoices: Invoice[]; payments: Payment[] }) {
  const due = invoices.filter((i) => i.status !== "void").reduce((s, i) => s + Number(i.total_amount), 0);
  const paid = payments.reduce((s, p) => s + Number(p.amount_paid), 0);
  const open = Math.max(due - paid, 0);
  const total = Math.max(due, 1);
  const wPaid = (paid / total) * 620, wOpen = (open / total) * 620;
  return (
    <div>
      <svg viewBox="0 0 640 60" width="100%" role="img" aria-label={i18nText("حالة التحصيل")}>
        <rect x={630 - wPaid} y={10} width={wPaid} height={26} rx={4} fill={colors.success} />
        <rect x={630 - wPaid - wOpen} y={10} width={wOpen} height={26} rx={4} fill={colors.warning} />
        <text direction="ltr" unicode-bidi="plaintext" x={630 - wPaid / 2} y={27} textAnchor="middle" fontSize={11} fill="#fff">{`محصّل ${paid.toFixed(2)}`}</text>
        {wOpen > 60 && <text direction="ltr" unicode-bidi="plaintext" x={630 - wPaid - wOpen / 2} y={27} textAnchor="middle" fontSize={11} fill={colors.text}>{`مستحق ${open.toFixed(2)}`}</text>}
        <text direction="ltr" unicode-bidi="plaintext" x={630} y={52} textAnchor="end" fontSize={10} fill={colors.textSecondary}>{`إجمالي الفواتير السارية: ${due.toFixed(2)} ريال`}</text>
      </svg>
    </div>
  );
}

export default function SignaturePrototypes() {
  const stations = useData(() => api<Station[]>("/api/v1/stations/?limit=100"));
  const areas = useData(() => api<Area[]>("/api/v1/areas/?limit=100"));
  const boxes = useData(() => api<Box[]>("/api/v1/distribution-boxes/?limit=100"));
  const meters = useData(() => api<Meter[]>("/api/v1/meters/?limit=200"));
  const alerts = useData(() => api<AlertRow[]>("/api/v1/alerts/?limit=100"));
  const readings = useData(() => api<Reading[]>("/api/v1/readings/?limit=200"));
  const invoices = useData(() => api<Invoice[]>("/api/v1/invoices/?limit=100"));
  const payments = useData(() => api<Payment[]>("/api/v1/payments/?limit=100"));
  const sampleInvoice = invoices?.find((i) => (i.slabs_breakdown ?? []).length > 0) ?? null;
  return (
    <div>
      <Typography variant="h2" sx={{ mb: 2 }}>{i18nText("نماذج عناصر التوقيع — بيانات حية (بوابة D4)")}</Typography>
      {stations && areas && boxes && meters && alerts && (
        <Section title={i18nText("1) خريطة الشبكة")} note="محطة ← مناطق ← صناديق ← عدادات؛ أخضر متصل، كهرمان صامت، أحمر عليه إنذار مفتوح.">
          <NetworkTopology stations={stations} areas={areas} boxes={boxes} meters={meters} alerts={alerts} />
        </Section>
      )}
      {sampleInvoice && (
        <Section title={i18nText("2) شريط الشرائح في الفاتورة")} note="كم من الاستهلاك وقع في كل شريحة وبأي مبلغ — يشرح سبب الإجمالي.">
          <SlabStackBar inv={sampleInvoice} />
        </Section>
      )}
      {meters && readings && (
        <Section title={i18nText("3) نبض العداد")} note="خط رفيع لآخر قراءات كل عداد يكشف الانتظام والانقطاع من النظرة الأولى.">
          <MeterPulse meters={meters} readings={readings} />
        </Section>
      )}
      {alerts && (
        <Section title={i18nText("4) الخط الزمني للإنذار")} note="نشأ ← أُشعر ← حُلّ: قصة الإنذار في ثلاث لحظات بدل جدول جاف.">
          <AlertTimeline alerts={alerts} />
        </Section>
      )}
      {invoices && payments && (
        <Section title={i18nText("5) شريط حالة التحصيل")} note="مستحق مقابل محصّل في شريط واحد مضغوط.">
          <CollectionBar invoices={invoices} payments={payments} />
        </Section>
      )}
    </div>
  );
}
