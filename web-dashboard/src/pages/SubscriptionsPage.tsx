import { i18nText } from "../i18n";
// شاشة الاشتراكات (3-C): إنشاء وتعديل حالة بلا حذف. away_since يضبطه الخادم.
import { Alert, Button, Chip, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Typography } from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, apiCached, hasPermission } from "../lib/api";
import { BUDGET_MODES, SUBSCRIPTION_STATUSES, fmtAden } from "../lib/day3";
import { mapServerError } from "../lib/errors";
import { useResourceList } from "../lib/useResourceList";

interface Subscription {
  subscription_id: string; station_id: string; account_number: string; subscriber_id: string; tariff_id: string;
  route_sequence: number; phase_type: string | null; insurance_deposit: string | null; opening_balance: string | null;
  budget_cap_amount: string | null; budget_mode: string | null; is_away_mode: boolean | null;
  away_since: string | null; status: string | null;
}
interface SubscriberOpt { subscriber_id: string; station_id: string; subscriber_code: string; full_name: string }
interface TariffOpt { tariff_id: string; tariff_code: string; tariff_name: string }

const STATUS_LABEL: Record<string, string> = Object.fromEntries(SUBSCRIPTION_STATUSES.map((o) => [o.value, o.label]));
const BUDGET_LABEL: Record<string, string> = Object.fromEntries(BUDGET_MODES.map((o) => [o.value, o.label]));

export default function SubscriptionsPage() {
  const { me } = useAuth();
  const canManage = hasPermission(me, "subscribers.create");
  const { rows, loading, error, reload } = useResourceList<Subscription>("/api/v1/subscriptions/");
  const [subs, setSubs] = useState<SubscriberOpt[]>([]);
  const [dialog, setDialog] = useState<{ mode: "create" | "edit"; row?: Subscription } | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);

  async function loadSubscribers() {
    const list = await api<SubscriberOpt[]>("/api/v1/subscribers/");
    setSubs(list);
    return list.map((s) => ({ value: s.subscriber_id, label: `${s.subscriber_code} — ${s.full_name}` }));
  }
  const subName = (id: string) => { const s = subs.find((x) => x.subscriber_id === id); return s ? s.subscriber_code : id.slice(0, 8); };

  const fields = [
    { name: "subscriber_id", label: "المشترك", type: "select" as const, required: true, loadOptions: loadSubscribers, disabled: dialog?.mode === "edit" },
    { name: "tariff_id", label: "التعرفة", type: "select" as const, required: true,
      loadOptions: async () => (await apiCached<TariffOpt[]>("/api/v1/tariffs/")).map((t) => ({ value: t.tariff_id, label: `${t.tariff_code} — ${t.tariff_name}` })) },
    { name: "account_number", label: "رقم الحساب", type: "code" as const, required: true, disabled: dialog?.mode === "edit" },
    { name: "route_sequence", label: "ترتيب المسار", type: "number" as const, required: true },
    { name: "phase_type", label: "الطور", type: "select" as const, options: [{ value: "1", label: "1 فاز" }, { value: "3", label: "3 فاز" }] },
    { name: "insurance_deposit", label: "التأمين", type: "money" as const },
    { name: "opening_balance", label: "الرصيد الافتتاحي", type: "money" as const },
    { name: "budget_cap_amount", label: "سقف الميزانية (اختياري)", type: "money" as const },
    { name: "budget_mode", label: "وضع الميزانية (اختياري)", type: "select" as const, options: BUDGET_MODES },
    { name: "is_away_mode", label: "وضع السفر", type: "switch" as const },
    ...(dialog?.mode === "edit" ? [{ name: "status", label: "الحالة", type: "select" as const, options: SUBSCRIPTION_STATUSES }] : []),
  ];

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError(""); setFieldErrors({});
    try {
      const body: Record<string, unknown> = {};
      for (const f of fields) {
        if (dialog.mode === "edit" && (f.name === "subscriber_id" || f.name === "account_number")) continue;
        const v = values[f.name];
        if (v === undefined || v === "") continue;
        if (f.name === "route_sequence") body[f.name] = Number(v);
        else if (f.name === "is_away_mode") body[f.name] = v === true;
        else body[f.name] = v; // المبالغ نصوصًا (Decimal)
      }
      if (dialog.mode === "create") {
        const sub = subs.find((x) => x.subscriber_id === values.subscriber_id);
        body.station_id = sub?.station_id;
        await api("/api/v1/subscriptions/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: "أُنشئ الاشتراك", severity: "success" });
      } else if (dialog.row) {
        await api(`/api/v1/subscriptions/${dialog.row.subscription_id}`, { method: "PATCH", body: JSON.stringify(body) });
        setNotice({ message: "حُدّث الاشتراك", severity: "success" });
      }
      setDialog(null); reload();
    } catch (e) {
      const m = mapServerError(e, { duplicateMessage: "رقم الحساب مستخدم من قبل" });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText("الاشتراكات")}</Typography>
        {canManage && <Button variant="contained" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة اشتراك")}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("رقم الحساب")}</TableCell><TableCell>{i18nText("المشترك")}</TableCell><TableCell>{i18nText("الطور")}</TableCell><TableCell>{i18nText("ترتيب المسار")}</TableCell>
            <TableCell>{i18nText("الرصيد الافتتاحي")}</TableCell><TableCell>{i18nText("وضع السفر")}</TableCell><TableCell>{i18nText("منذ")}</TableCell><TableCell>{i18nText("الحالة")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((s) => (
              <TableRow key={s.subscription_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{s.account_number}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{subName(s.subscriber_id)}</TableCell>
                <TableCell>{s.phase_type ?? "-"}</TableCell>
                <TableCell>{s.route_sequence}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{s.opening_balance ?? "-"}</TableCell>
                <TableCell>{s.is_away_mode ? <Chip size="small" label={i18nText("سفر")} color="warning" /> : "-"}</TableCell>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAden(s.away_since)}</TableCell>
                <TableCell><Chip size="small" label={STATUS_LABEL[s.status ?? ""] ?? s.status ?? "-"} color={s.status === "active" ? "success" : "default"} /></TableCell>
                {canManage && <TableCell><Button size="small" onClick={() => setDialog({ mode: "edit", row: s })}>{i18nText("تعديل")}</Button></TableCell>}
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={9}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog open={!!dialog} title={dialog?.mode === "create" ? "إضافة اشتراك" : "تعديل اشتراك"} fields={fields}
        initialValues={dialog?.row ? {
          subscriber_id: dialog.row.subscriber_id, tariff_id: dialog.row.tariff_id, account_number: dialog.row.account_number,
          route_sequence: String(dialog.row.route_sequence), phase_type: dialog.row.phase_type ?? "",
          insurance_deposit: dialog.row.insurance_deposit ?? "", opening_balance: dialog.row.opening_balance ?? "",
          budget_cap_amount: dialog.row.budget_cap_amount ?? "", budget_mode: dialog.row.budget_mode ?? "",
          is_away_mode: dialog.row.is_away_mode === true, status: dialog.row.status ?? "",
        } : {}}
        busy={busy} formError={formError} fieldErrors={fieldErrors} onSubmit={submit} onClose={() => setDialog(null)} />
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
