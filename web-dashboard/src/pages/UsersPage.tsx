// شاشة إدارة المستخدمين (R1): قائمة/إنشاء/تعديل/حالة/أدوار/محطات — على endpoints موجودة.
// البوابات: users.view للعرض، users.create للإنشاء، users.update لبقية الإجراءات.
import {
  Alert, Button, Checkbox, Chip, Dialog, DialogActions, DialogContent, DialogTitle,
  FormControl, InputLabel, ListItemText, MenuItem, OutlinedInput, Paper, Select,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { i18nText } from "../i18n";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";
import { colors } from "../design/tokens";

interface UserRow {
  user_id: string; username: string; full_name: string; phone: string;
  user_type: string; status: string; roles: string[]; station_ids: string[];
}
interface Role { role_id: string; role_code: string; role_name: string }
interface Station { station_id: string; station_code: string; station_name: string }

type DialogKind = "create" | "edit" | "status" | "roles" | "stations";

export default function UsersPage() {
  const { me } = useAuth();
  const canCreate = hasPermission(me, "users.create");
  const canUpdate = hasPermission(me, "users.update");
  const users = useResourceList<UserRow>("/api/v1/users/?limit=200");
  const stations = useResourceList<Station>("/api/v1/stations/?limit=200");
  const [notice, setNotice] = useState<Notice | null>(null);
  const [dialog, setDialog] = useState<DialogKind | null>(null);
  const [target, setTarget] = useState<UserRow | null>(null);
  const [busy, setBusy] = useState(false);
  const [formErr, setFormErr] = useState("");
  const [form, setForm] = useState<Record<string, string>>({});
  const [selRoles, setSelRoles] = useState<string[]>([]);
  const [selStations, setSelStations] = useState<string[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [rolesNote, setRolesNote] = useState("");

  async function loadRoles() {
    if (roles.length) return;
    try { setRoles(await api<Role[]>("/api/v1/rbac/roles")); setRolesNote(""); }
    catch { setRolesNote(i18nText("تعذّر تحميل الأدوار (تحتاج صلاحية settings.manage على الحساب)")); }
  }

  function open(kind: DialogKind, row?: UserRow) {
    setFormErr(""); setTarget(row ?? null);
    if (kind === "create") { setForm({ username: "", full_name: "", phone: "", email: "", password: "", user_type: "employee" }); setSelRoles([]); setSelStations([]); void loadRoles(); }
    if (kind === "edit" && row) setForm({ full_name: row.full_name, user_type: row.user_type });
    if (kind === "status" && row) setForm({ status: row.status });
    if (kind === "roles" && row) { setSelRoles(row.roles); void loadRoles(); }
    if (kind === "stations" && row) setSelStations(row.station_ids);
    setDialog(kind);
  }

  async function submit() {
    if (!dialog) return;
    setBusy(true); setFormErr("");
    try {
      if (dialog === "create") {
        await api<UserRow>("/api/v1/users/", { method: "POST", body: JSON.stringify({ ...form, role_codes: selRoles, station_ids: selStations }) });
        setNotice({ message: i18nText("أُنشئ المستخدم"), severity: "success" });
      } else if (target && dialog === "edit") {
        await api<UserRow>(`/api/v1/users/${target.user_id}`, { method: "PATCH", body: JSON.stringify({ full_name: form.full_name, user_type: form.user_type }) });
        setNotice({ message: i18nText("حُفظ التعديل"), severity: "success" });
      } else if (target && dialog === "status") {
        await api<UserRow>(`/api/v1/users/${target.user_id}/status?status=${encodeURIComponent(form.status)}`, { method: "PATCH" });
        setNotice({ message: i18nText("حُدّثت الحالة"), severity: "success" });
      } else if (target && dialog === "roles") {
        await api<UserRow>(`/api/v1/users/${target.user_id}/roles`, { method: "PUT", body: JSON.stringify({ role_codes: selRoles }) });
        setNotice({ message: i18nText("حُدّثت الأدوار"), severity: "success" });
      } else if (target && dialog === "stations") {
        await api<UserRow>(`/api/v1/users/${target.user_id}/stations`, { method: "PUT", body: JSON.stringify({ station_ids: selStations }) });
        setNotice({ message: i18nText("حُدّثت المحطات"), severity: "success" });
      }
      setDialog(null); users.reload();
    } catch (e) {
      setFormErr(i18nText(mapServerError(e, { conflictMessage: "رُفض الإجراء: تحقق من البيانات أو الصلاحيات" }).formMessage));
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="page-heading">
        <div><h1>{i18nText("إدارة المستخدمين")}</h1><div className="page-subtitle">{i18nText("عرض المستخدمين وإنشاؤهم وتعديل بياناتهم وحالتهم وأدوارهم ومحطاتهم.")}</div></div>
        <div className="page-actions">
          {canCreate && <Button variant="contained" onClick={() => open("create")}>{i18nText("إنشاء مستخدم")}</Button>}
        </div>
      </div>
      {users.error && <Alert severity="warning" sx={{ mb: 2 }}>{users.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>{i18nText("اسم المستخدم")}</TableCell>
              <TableCell>{i18nText("الاسم")}</TableCell>
              <TableCell>{i18nText("النوع")}</TableCell>
              <TableCell>{i18nText("الحالة")}</TableCell>
              <TableCell>{i18nText("الأدوار")}</TableCell>
              <TableCell>{i18nText("المحطات")}</TableCell>
              <TableCell>{i18nText("إجراءات")}</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {users.rows.map((u) => (
              <TableRow key={u.user_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{u.username}</TableCell>
                <TableCell>{u.full_name}</TableCell>
                <TableCell>{u.user_type}</TableCell>
                <TableCell>
                  <Chip size="small" color={u.status === "active" ? "success" : "default"} label={i18nText(u.status === "active" ? "فعّال" : u.status === "disabled" ? "معطّل" : "موقوف")} />
                </TableCell>
                <TableCell>{u.roles.map((r) => <Chip key={r} size="small" sx={{ mr: 0.5 }} label={r} />)}</TableCell>
                <TableCell>{u.station_ids.length}</TableCell>
                <TableCell>
                  {canUpdate && <>
                    <Button size="small" onClick={() => open("edit", u)}>{i18nText("تعديل")}</Button>
                    <Button size="small" onClick={() => open("status", u)}>{i18nText("الحالة")}</Button>
                    <Button size="small" onClick={() => open("roles", u)}>{i18nText("الأدوار")}</Button>
                    <Button size="small" onClick={() => open("stations", u)}>{i18nText("المحطات")}</Button>
                  </>}
                </TableCell>
              </TableRow>
            ))}
            {!users.loading && users.rows.length === 0 && (
              <TableRow><TableCell colSpan={7}>{i18nText("لا يوجد مستخدمون")}</TableCell></TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={dialog === "create" || dialog === "edit"} onClose={() => !busy && setDialog(null)} fullWidth maxWidth="sm">
        <DialogTitle>{dialog === "create" ? i18nText("إنشاء مستخدم") : i18nText("تعديل مستخدم")}</DialogTitle>
        <DialogContent>
          {formErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{formErr}</div>}
          {dialog === "create" && <>
            <TextField fullWidth margin="dense" label={i18nText("اسم المستخدم")} required value={form.username ?? ""} onChange={(e) => setForm({ ...form, username: e.target.value })} />
            <TextField fullWidth margin="dense" label={i18nText("البريد الإلكتروني")} required value={form.email ?? ""} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <TextField fullWidth margin="dense" type="password" label={i18nText("كلمة السر")} required value={form.password ?? ""} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </>}
          <TextField fullWidth margin="dense" label={i18nText("الاسم الكامل")} required value={form.full_name ?? ""} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          {dialog === "create" && <TextField fullWidth margin="dense" label={i18nText("الجوال")} required value={form.phone ?? ""} onChange={(e) => setForm({ ...form, phone: e.target.value })} />}
          <TextField fullWidth margin="dense" label={i18nText("نوع المستخدم")} value={form.user_type ?? ""} onChange={(e) => setForm({ ...form, user_type: e.target.value })} />
          {dialog === "create" && rolesNote && <Alert severity="info" sx={{ mt: 1 }}>{rolesNote}</Alert>}
          {dialog === "create" && <>
            <FormControl fullWidth margin="dense">
              <InputLabel>{i18nText("الأدوار (اختياري)")}</InputLabel>
              <Select multiple value={selRoles} onChange={(e) => setSelRoles(typeof e.target.value === "string" ? e.target.value.split(",") : e.target.value)}
                input={<OutlinedInput label={i18nText("الأدوار (اختياري)")} />}
                renderValue={(v) => v.map((r) => r).join("، ")}>
                {roles.map((r) => <MenuItem key={r.role_id} value={r.role_code}><Checkbox checked={selRoles.includes(r.role_code)} /><ListItemText primary={`${r.role_name} (${r.role_code})`} /></MenuItem>)}
              </Select>
            </FormControl>
            <FormControl fullWidth margin="dense">
              <InputLabel>{i18nText("المحطات (اختياري)")}</InputLabel>
              <Select multiple value={selStations} onChange={(e) => setSelStations(typeof e.target.value === "string" ? e.target.value.split(",") : e.target.value)}
                input={<OutlinedInput label={i18nText("المحطات (اختياري)")} />}
                renderValue={(v) => v.map((s) => stations.rows.find((x) => x.station_id === s)?.station_code ?? s).join("، ")}>
                {stations.rows.map((s) => <MenuItem key={s.station_id} value={s.station_id}><Checkbox checked={selStations.includes(s.station_id)} /><ListItemText primary={`${s.station_code} — ${s.station_name}`} /></MenuItem>)}
              </Select>
            </FormControl>
          </>}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialog(null)} disabled={busy}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" disabled={busy} onClick={() => void submit()}>{i18nText("حفظ")}</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={dialog === "status"} onClose={() => !busy && setDialog(null)} maxWidth="xs" fullWidth>
        <DialogTitle>{i18nText("تغيير الحالة")}</DialogTitle>
        <DialogContent>
          {formErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{formErr}</div>}
          <TextField select fullWidth margin="dense" label={i18nText("الحالة")} value={form.status ?? ""} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            <MenuItem value="active">{i18nText("فعّال")}</MenuItem>
            <MenuItem value="disabled">{i18nText("معطّل")}</MenuItem>
            <MenuItem value="suspended">{i18nText("موقوف")}</MenuItem>
          </TextField>
          <Typography variant="body2">{i18nText("التغيير يسري فورًا على الدخول القادم للمستخدم.")}</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialog(null)} disabled={busy}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" disabled={busy} onClick={() => void submit()}>{i18nText("تأكيد")}</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={dialog === "roles"} onClose={() => !busy && setDialog(null)} maxWidth="xs" fullWidth>
        <DialogTitle>{i18nText("أدوار المستخدم")}</DialogTitle>
        <DialogContent>
          {formErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{formErr}</div>}
          {rolesNote && <Alert severity="info" sx={{ mb: 1 }}>{rolesNote}</Alert>}
          <FormControl fullWidth margin="dense">
            <InputLabel>{i18nText("الأدوار")}</InputLabel>
            <Select multiple value={selRoles} onChange={(e) => setSelRoles(typeof e.target.value === "string" ? e.target.value.split(",") : e.target.value)}
              input={<OutlinedInput label={i18nText("الأدوار")} />}
              renderValue={(v) => v.join("، ")}>
              {roles.map((r) => <MenuItem key={r.role_id} value={r.role_code}><Checkbox checked={selRoles.includes(r.role_code)} /><ListItemText primary={`${r.role_name} (${r.role_code})`} /></MenuItem>)}
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialog(null)} disabled={busy}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" disabled={busy} onClick={() => void submit()}>{i18nText("حفظ")}</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={dialog === "stations"} onClose={() => !busy && setDialog(null)} maxWidth="xs" fullWidth>
        <DialogTitle>{i18nText("محطات المستخدم")}</DialogTitle>
        <DialogContent>
          {formErr && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{formErr}</div>}
          <FormControl fullWidth margin="dense">
            <InputLabel>{i18nText("المحطات")}</InputLabel>
            <Select multiple value={selStations} onChange={(e) => setSelStations(typeof e.target.value === "string" ? e.target.value.split(",") : e.target.value)}
              input={<OutlinedInput label={i18nText("المحطات")} />}
              renderValue={(v) => v.map((s) => stations.rows.find((x) => x.station_id === s)?.station_code ?? s).join("، ")}>
              {stations.rows.map((s) => <MenuItem key={s.station_id} value={s.station_id}><Checkbox checked={selStations.includes(s.station_id)} /><ListItemText primary={`${s.station_code} — ${s.station_name}`} /></MenuItem>)}
            </Select>
          </FormControl>
          <Typography variant="body2">{i18nText("قائمة المحطات التي يرى صلاحياتها المستخدم.")}</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialog(null)} disabled={busy}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" disabled={busy} onClick={() => void submit()}>{i18nText("حفظ")}</Button>
        </DialogActions>
      </Dialog>

      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
