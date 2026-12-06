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
  const [note, setNote] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<Notice | null>(null);
  const rows = alerts.rows.filter((a) => filter === "all" || (filter === "open" ? !a.is_resolved : !!a.is_resolved));

  async function resolve() {
    if (!target) return;
    setBusy(true); setErr("");
    try {
      await api(`/api/v1/alerts/${target.alert_id}/resolve`, { method: "POST", body: JSON.stringify({ resolution_note: note || null }) });
      setTarget(null); setNote(""); alerts.reload(); setNotice({ message: "حُلّ الإنذار", severity: "success" });
    } catch (e) { setErr(mapServerError(e, { conflictMessage: "الإنذار محلول سابقًا" }).formMessage); } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">الإنذارات</Typography>
        <Button variant="outlined" onClick={() => downloadCsv("alerts.csv", ["الشدة","النوع","العداد","الرسالة","التاريخ","محلول"], rows.map((r) => [r.severity, r.alert_type, serial[r.meter_id], r.message, r.created_at, r.is_resolved ? "نعم" : "لا"]))}>تصدير CSV</Button><TextField select size="small" label="العرض" value={filter} onChange={(e) => setFilter(e.target.value)} sx={{ minWidth: 160 }}>
          <MenuItem value="open">المفتوحة</MenuItem><MenuItem value="resolved">المحلولة</MenuItem><MenuItem value="all">الكل</MenuItem>
        </TextField>
      </div>
      {alerts.error && <Alert severity="error" sx={{ mb: 2 }}>{alerts.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow><TableCell>الشدة</TableCell><TableCell>النوع</TableCell><TableCell>العداد</TableCell><TableCell>الرسالة</TableCell><TableCell>التاريخ (عدن)</TableCell><TableCell>الحالة</TableCell>{canManage && <TableCell>إجراءات</TableCell>}</TableRow></TableHead>
          <TableBody>
            {rows.map((a) => (
              <TableRow key={a.alert_id}>
                <TableCell><Chip size="small" color={SEVERITY[a.severity]?.color ?? "default"} label={SEVERITY[a.severity]?.label ?? a.severity} /></TableCell>
                <TableCell>{ALERT_TYPE[a.alert_type] ?? a.alert_type}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{serial[a.meter_id] ?? "-"}</TableCell>
                <TableCell>{a.message}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtDateTimeAden(a.created_at)}</TableCell>
                <TableCell>{a.is_resolved ? <Chip size="small" color="success" label="محلول" /> : <Chip size="small" label="مفتوح" />}</TableCell>
                {canManage && <TableCell>{!a.is_resolved && <Button size="small" onClick={() => { setTarget(a); setNote(""); setErr(""); }}>تم الحل</Button>}</TableCell>}
              </TableRow>
            ))}
            {!alerts.loading && rows.length === 0 && <TableRow><TableCell colSpan={7}>لا توجد إنذارات {filter === "open" ? "مفتوحة" : ""}. تظهر هنا تلقائيًا عند تراجع قراءة أو صمت عداد.</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <Dialog open={!!target} onClose={() => !busy && setTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>حل الإنذار</DialogTitle>
        <DialogContent>
          {err && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{err}</div>}
          <Typography variant="body2" sx={{ mb: 1 }}>{target?.message}</Typography>
          <TextField fullWidth margin="dense" label="ملاحظة الحل" value={note} onChange={(e) => setNote(e.target.value)} />
        </DialogContent>
        <DialogActions><Button onClick={() => setTarget(null)} disabled={busy}>إلغاء</Button><Button variant="contained" disabled={busy} onClick={() => void resolve()}>تأكيد الحل</Button></DialogActions>
      </Dialog>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
