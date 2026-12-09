import { i18nText } from "../i18n";
// شاشة الإنذارات (5-F4): شارة الشدة بالألوان، حل الإنذار بملاحظة، ربط بالعداد. استعلام دوري.
import { Alert, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useMemo, useState } from "react";
import { useAuth } from "../auth";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { fmtDateTimeAden } from "../lib/day4";
import { mapServerError } from "../lib/errors";
import { POLL_MS, useResourceList } from "../lib/useResourceList";
import { downloadCsv } from "../lib/csv";
import { colors } from "../design/tokens";
import { canRecordInspection, maintenanceBody } from "../lib/maintenance";

interface AlertRow { alert_id: string; meter_id: string; alert_type: string; severity: string; message: string; is_resolved: boolean | null; resolved_at: string | null; resolution_note: string | null; created_at: string | null }
interface Meter { meter_id: string; meter_serial: string }
export const SEVERITY: Record<string, { label: string; color: "error" | "warning" | "info" | "default" }> = {
  high: { label: "عالية", color: "error" }, medium: { label: "متوسطة", color: "warning" }, low: { label: "منخفضة", color: "info" },
};
export const ALERT_TYPE: Record<string, string> = { reading_regression: "تراجع القراءة", consumption_spike: "قفزة استهلاك", meter_silent: "عداد صامت" };

export default function AlertsPage() {
  const { me } = useAuth();
  const canManage = hasPermission(me, "alerts.manage");
  const alerts = useResourceList<AlertRow>("/api/v1/alerts/?limit=200", POLL_MS);
  const meters = useResourceList<Meter>("/api/v1/meters/?limit=200");
  const serial = useMemo(() => Object.fromEntries(meters.rows.map((m) => [m.meter_id, m.meter_serial])), [meters.rows]);
  const [filter, setFilter] = useState("open");
  const [target, setTarget] = useState<AlertRow | null>(null);
  // G6: تسجيل فحص (POST /maintenance/ الموجود) بجانب زر «تم الحل».
  const canInspect = hasPermission(me, "maintenance.manage");
  const [inspectTarget, setInspectTarget] = useState<AlertRow | null>(null);
  const [inspectNote, setInspectNote] = useState("");
  const [inspectErr, setInspectErr] = useState("");
  const [note, setNote] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<Notice | null>(null);
  const rows = alerts.rows.filter((a) => filter === "all" || (filter === "open" ? !a.is_resolved : !!a.is_resolved));
  const openRows = alerts.rows.filter((alert) => !alert.is_resolved);
  const resolvedCount = alerts.rows.filter((alert) => !!alert.is_resolved).length;
  const highCount = openRows.filter((alert) => alert.severity === "high").length;
  const mediumCount = openRows.filter((alert) => alert.severity === "medium").length;

  async function recordInspection() {
    if (!inspectTarget) return;
    setBusy(true); setInspectErr("");
    try {
      await api("/api/v1/maintenance/", {
        method: "POST",
        body: JSON.stringify(maintenanceBody(inspectTarget, inspectNote)),
      });
      setInspectTarget(null); setInspectNote("");
      setNotice({ message: i18nText("سُجل الفحص الميداني"), severity: "success" });
    } catch (e) {
      setInspectErr(i18nText(mapServerError(e, { conflictMessage: "تعذر تسجيل الفحص لهذا العداد" }).formMessage));
    } finally { setBusy(false); }
  }

  async function resolve() {
    if (!target) return;
    setBusy(true); setErr("");
    try {
      await api(`/api/v1/alerts/${target.alert_id}/resolve`, { method: "POST", body: JSON.stringify({ resolution_note: note || null }) });
      setTarget(null); setNote(""); alerts.reload(); setNotice({ message: i18nText("حُلّ الإنذار"), severity: "success" });
    } catch (e) { setErr(i18nText(mapServerError(e, { conflictMessage: "الإنذار محلول سابقًا" }).formMessage)); } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="page-heading">
        <div><h1>{i18nText("مركز التنبيهات")}</h1><div className="page-subtitle">{i18nText("مراقبة حالات التراجع وقفزات الاستهلاك وانقطاع اتصال العدادات، مع توثيق قرار المعالجة.")}</div></div>
        <div className="page-actions">
          <Button variant="outlined" onClick={() => downloadCsv("alerts.csv", ["الشدة","النوع","العداد","الرسالة","التاريخ","محلول"], rows.map((r) => [r.severity, r.alert_type, serial[r.meter_id], r.message, r.created_at, r.is_resolved ? "نعم" : "لا"]))}>{i18nText("تصدير CSV")}</Button>
          <TextField select size="small" label={i18nText("العرض")} value={filter} onChange={(e) => setFilter(e.target.value)} sx={{ minWidth: 145 }}>
            <MenuItem value="open">{i18nText("المفتوحة")}</MenuItem><MenuItem value="resolved">{i18nText("المحلولة")}</MenuItem><MenuItem value="all">{i18nText("الكل")}</MenuItem>
          </TextField>
        </div>
      </div>
      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("إنذارات مفتوحة")}</span><strong className={openRows.length ? "module-tone-warning" : "module-tone-success"}>{openRows.length}</strong><span className="module-metric-note">{i18nText("تحتاج مراجعة أو توثيق حل")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("عالية الخطورة")}</span><strong className={highCount ? "module-tone-danger" : ""}>{highCount}</strong><span className="module-metric-note">{i18nText("تراجع قراءة أو حالات عالية")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("متوسطة الخطورة")}</span><strong>{mediumCount}</strong><span className="module-metric-note">{i18nText("منها صمت العداد وقفزة الاستهلاك")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("تمت معالجتها")}</span><strong className="module-tone-success">{resolvedCount}</strong><span className="module-metric-note">{i18nText("إنذار موثق الإغلاق")}</span></article>
      </div>
      {alerts.error && <Alert severity="error" sx={{ mb: 2 }}>{alerts.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small" sx={{ minWidth: 980 }}>
          <TableHead><TableRow><TableCell>{i18nText("الشدة")}</TableCell><TableCell>{i18nText("النوع")}</TableCell><TableCell>{i18nText("العداد")}</TableCell><TableCell>{i18nText("الرسالة")}</TableCell><TableCell>{i18nText("التاريخ (عدن)")}</TableCell><TableCell>{i18nText("الحالة")}</TableCell>{(canManage || canInspect) && <TableCell>{i18nText("إجراءات")}</TableCell>}</TableRow></TableHead>
          <TableBody>
            {rows.map((a) => (
              <TableRow key={a.alert_id}>
                <TableCell><Chip size="small" color={SEVERITY[a.severity]?.color ?? "default"} label={SEVERITY[a.severity] ? i18nText(SEVERITY[a.severity].label) : a.severity} /></TableCell>
                <TableCell>{ALERT_TYPE[a.alert_type] ? i18nText(ALERT_TYPE[a.alert_type]) : a.alert_type}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{serial[a.meter_id] ?? "-"}</TableCell>
                <TableCell sx={{ minWidth: 240, whiteSpace: "normal", lineHeight: 1.6 }}>{a.message}</TableCell>
                <TableCell dir="ltr" sx={{ minWidth: 176 }} style={{ textAlign: "right" }}>{fmtDateTimeAden(a.created_at)}</TableCell>
                <TableCell>{a.is_resolved ? <Chip size="small" color="success" label={i18nText("محلول")} /> : <Chip size="small" label={i18nText("مفتوح")} />}</TableCell>
                {(canManage || canInspect) && <TableCell>
                  {canInspect && canRecordInspection(canInspect, a) && (
                    <Button size="small" variant="outlined" sx={{ mr: 1 }}
                      onClick={() => { setInspectTarget(a); setInspectNote(""); setInspectErr(""); }}>
                      {i18nText("تسجيل فحص")}
                    </Button>
                  )}
                  {canManage && !a.is_resolved && <Button size="small" onClick={() => { setTarget(a); setNote(""); setErr(""); }}>{i18nText("تم الحل")}</Button>}
                </TableCell>}
              </TableRow>
            ))}
            {!alerts.loading && rows.length === 0 && <TableRow><TableCell colSpan={canManage || canInspect ? 7 : 6}>{i18nText("لا توجد إنذارات")} {filter === "open" ? i18nText("مفتوحة") : ""}. {i18nText("تظهر هنا تلقائيًا عند تراجع قراءة أو صمت عداد.")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <Dialog open={!!target} onClose={() => !busy && setTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>{i18nText("حل الإنذار")}</DialogTitle>
        <DialogContent>
          {err && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{err}</div>}
          <Typography variant="body2" sx={{ mb: 1 }}>{target?.message}</Typography>
          <TextField fullWidth margin="dense" label={i18nText("ملاحظة الحل")} value={note} onChange={(e) => setNote(e.target.value)} />
        </DialogContent>
        <DialogActions><Button onClick={() => setTarget(null)} disabled={busy}>{i18nText("إلغاء")}</Button><Button variant="contained" disabled={busy} onClick={() => void resolve()}>{i18nText("تأكيد الحل")}</Button></DialogActions>
      </Dialog>
      <Dialog open={!!inspectTarget} onClose={() => !busy && setInspectTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>{i18nText("تسجيل فحص ميداني")}</DialogTitle>
        <DialogContent>
          {inspectErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{inspectErr}</div>}
          <Typography variant="body2" sx={{ mb: 1 }}>
            {i18nText("يُسجل سجل صيانة للعداد بعد الفحص. لا يغيّر حالة التنبيه — استخدم «تم الحل» بعد المعالجة.")}
          </Typography>
          <Typography variant="caption" sx={{ display: "block", mb: 1 }}>{inspectTarget?.message}</Typography>
          <TextField fullWidth margin="dense" multiline minRows={2} label={i18nText("ملاحظة الفحص (اختياري)")}
            value={inspectNote} onChange={(e) => setInspectNote(e.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setInspectTarget(null)} disabled={busy}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" disabled={busy} onClick={() => void recordInspection()}>{i18nText("حفظ الفحص")}</Button>
        </DialogActions>
      </Dialog>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
