// مصفوفة الأدوار×الصلاحيات (R2): عرض وتعديل عبر endpoints موجودة خلف settings.manage.
// PUT /api/v1/rbac/roles/{id}/permissions — تحذير الفورية ظاهر قبل الحفظ.
import {
  Alert, Button, Checkbox, Chip, Paper, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Typography,
} from "@mui/material";
import { useEffect, useMemo, useState } from "react";
import { Notifier, type Notice } from "../components/Notifier";
import { api } from "../lib/api";
import { i18nText } from "../i18n";
import { mapServerError } from "../lib/errors";
import { colors } from "../design/tokens";

interface RoleRow { role_id: string; role_code: string; role_name: string; permission_codes: string[] }
interface Permission { permission_id: string; permission_code: string; module_name: string; description: string | null }

export default function RolesMatrixPage() {
  const [roles, setRoles] = useState<RoleRow[]>([]);
  const [perms, setPerms] = useState<Permission[]>([]);
  const [edits, setEdits] = useState<Record<string, string[]>>({});
  const [error, setError] = useState("");
  const [busyRole, setBusyRole] = useState("");
  const [notice, setNotice] = useState<Notice | null>(null);

  useEffect(() => {
    Promise.all([
      api<RoleRow[]>("/api/v1/rbac/roles"),
      api<Permission[]>("/api/v1/rbac/permissions"),
    ]).then(([r, p]) => {
      setRoles(r); setPerms(p);
      setEdits(Object.fromEntries(r.map((row) => [row.role_id, [...row.permission_codes]])));
    }).catch((e: Error) => setError(e.message));
  }, []);

  const modules = useMemo(() => {
    const order: string[] = [];
    for (const p of perms) if (!order.includes(p.module_name)) order.push(p.module_name);
    return order.map((m) => ({ module: m, items: perms.filter((p) => p.module_name === m) }));
  }, [perms]);

  const flat = useMemo(() => modules.flatMap((g) => g.items), [modules]);

  function isDirty(role: RoleRow): boolean {
    const current = edits[role.role_id] ?? [];
    const original = role.permission_codes;
    return current.length !== original.length || current.some((c) => !original.includes(c));
  }

  function toggle(roleId: string, code: string) {
    setEdits((prev) => {
      const set = new Set(prev[roleId] ?? []);
      if (set.has(code)) set.delete(code); else set.add(code);
      return { ...prev, [roleId]: [...set] };
    });
  }

  async function save(role: RoleRow) {
    setBusyRole(role.role_id);
    try {
      const codes = edits[role.role_id] ?? [];
      await api(`/api/v1/rbac/roles/${role.role_id}/permissions`, { method: "PUT", body: JSON.stringify({ permission_codes: codes }) });
      setRoles((prev) => prev.map((r) => (r.role_id === role.role_id ? { ...r, permission_codes: codes } : r)));
      setNotice({ message: i18nText("حُفظت الصلاحيات — التغيير ساري فورًا على الجلسات النشطة"), severity: "success" });
    } catch (e) {
      setNotice({ message: i18nText(mapServerError(e, { conflictMessage: "فشل حفظ الصلاحيات" }).formMessage), severity: "error" });
    } finally { setBusyRole(""); }
  }

  if (error) return <Alert severity="warning">{error}</Alert>;
  if (!roles.length) return <Typography>{i18nText("جارٍ التحميل...")}</Typography>;

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>{i18nText("مصفوفة الأدوار والصلاحيات")}</h1>
          <div className="page-subtitle">{i18nText("صف لكل دور وعمود لكل صلاحية — علّم ثم احفظ لكل دور.")}</div>
        </div>
      </div>
      <Alert severity="warning" sx={{ mb: 2 }}>
        {i18nText("تنبيه: أي تغيير هنا يسري فورًا على جميع الجلسات النشطة — راجع قبل الحفظ.")}
      </Alert>
      <TableContainer component={Paper} sx={{ maxHeight: "65vh" }}>
        <Table size="small" stickyHeader>
          <TableHead>
            <TableRow>
              <TableCell sx={{ minWidth: 170, position: "sticky", background: "background.paper", zIndex: 2 }}>{i18nText("الدور")}</TableCell>
              {flat.map((p) => (
                <TableCell key={p.permission_id} align="center" sx={{ minWidth: 74, maxWidth: 90, verticalAlign: "bottom", position: "sticky", background: "background.paper", zIndex: 1 }}
                  title={p.description ?? p.permission_code}>
                  <div style={{ fontSize: 10, writingMode: "horizontal-tb", wordBreak: "break-word", lineHeight: 1.2 }}>{p.permission_code}</div>
                </TableCell>
              ))}
              <TableCell sx={{ minWidth: 90 }}>{i18nText("إجراءات")}</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {roles.map((role) => {
              const current = edits[role.role_id] ?? [];
              return (
                <TableRow key={role.role_id} hover>
                  <TableCell>
                    <b>{role.role_name}</b>
                    <div dir="ltr" style={{ fontSize: 11, opacity: 0.7 }}>{role.role_code}</div>
                    {isDirty(role) && <Chip size="small" color="warning" label={i18nText("تعديلات غير محفوظة")} sx={{ mt: 0.5 }} />}
                  </TableCell>
                  {flat.map((p) => (
                    <TableCell key={p.permission_id} align="center" padding="checkbox">
                      <Checkbox size="small" checked={current.includes(p.permission_code)}
                        onChange={() => toggle(role.role_id, p.permission_code)}
                        inputProps={{ "aria-label": `${role.role_code} ${p.permission_code}` }} />
                    </TableCell>
                  ))}
                  <TableCell>
                    <Button size="small" variant="contained" disabled={!isDirty(role) || busyRole === role.role_id}
                      onClick={() => void save(role)}>{i18nText("حفظ")}</Button>
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>
      <Typography variant="body2" sx={{ mt: 1, color: colors.textSecondary }}>
        {i18nText("الصلاحية تُغيَّر لكل دور على حدة — الإصدار الفوري بعد الحفظ.")}
      </Typography>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
