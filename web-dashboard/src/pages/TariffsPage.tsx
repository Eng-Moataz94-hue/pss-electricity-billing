import { i18nText } from "../i18n";
// شاشة التعرفات والشرائح (H): إنشاء/تعديل تعرفة + محرر شرائح + معاينة حساب.
import {
  Alert, Button, Chip, Dialog, DialogContent, DialogTitle, Paper, Table, TableBody, TableCell,
  TableContainer, TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useMemo, useState } from "react";
import { useAuth } from "../auth";
import { FormDialog, type FormValues } from "../components/FormDialog";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { mapServerError } from "../lib/errors";
import { calcBill, validateSlabs, type SlabInput } from "../lib/tariffCalc";
import { useResourceList } from "../lib/useResourceList";

interface Tariff {
  tariff_id: string; station_id: string | null; tariff_code: string; tariff_name: string;
  pricing_type: string; fixed_fee_1phase: string; fixed_fee_3phase: string;
  other_fixed_fees: string | null; effective_from: string | null; effective_to: string | null; is_active: boolean | null;
}
interface Slab { slab_id: string; slab_order: number; from_kwh: string; to_kwh: string | null; price_per_kwh: string }
interface Station { station_id: string; station_name: string }

const TARIFF_FIELDS = (stations: Station[], editing: boolean, isActive: boolean) => [
  { name: "tariff_code", label: "كود التعرفة", type: "code" as const, required: true, disabled: editing },
  { name: "tariff_name", label: "اسم التعرفة", required: true },
  { name: "pricing_type", label: "نوع التسعير", type: "code" as const, required: true, helperText: "كود ثابت مثل tiered" },
  { name: "station_id", label: "المحطة (فارغ = تعرفة عامة)", type: "select" as const,
    options: [{ value: "", label: "عامة" }, ...stations.map((s) => ({ value: s.station_id, label: s.station_name }))] },
  { name: "fixed_fee_1phase", label: "الرسم الثابت (1 فاز)", type: "money" as const, required: true },
  { name: "fixed_fee_3phase", label: "الرسم الثابت (3 فاز)", type: "money" as const, required: true },
  { name: "other_fixed_fees", label: "رسوم أخرى (اختياري)", type: "money" as const },
  { name: "effective_from", label: "سارية من", type: "date" as const },
  { name: "effective_to", label: "سارية إلى", type: "date" as const },
  { name: "is_active", label: "فعّالة", type: "switch" as const },
  ...(isActive ? [{ name: "_warn", label: "", type: "text" as const, disabled: true, helperText: "تنبيه: الفواتير الصادرة تحتفظ بالتعرفة لحظة إصدارها" }] : []),
];

export default function TariffsPage() {
  const { me } = useAuth();
  const { rows, loading, error, reload } = useResourceList<Tariff>("/api/v1/tariffs/");
  const { rows: stations } = useResourceList<Station>("/api/v1/stations/");
  const canManage = hasPermission(me, "tariffs.manage");
  const [dialog, setDialog] = useState<{ mode: "create" | "edit"; row?: Tariff } | null>(null);
  const [slabTariff, setSlabTariff] = useState<Tariff | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError(""); setFieldErrors({});
    try {
      const body: Record<string, unknown> = {};
      for (const f of TARIFF_FIELDS(stations, dialog.mode === "edit", !!dialog.row?.is_active)) {
        if (f.disabled || f.name === "_warn") continue;
        const v = values[f.name];
        if (f.name === "is_active") { body.is_active = v === true; continue; }
        if (v === undefined || v === "") continue;
        body[f.name] = v; // المبالغ نصًا؛ الخادم يحوّلها Decimal
      }
      if (dialog.mode === "create") {
        await api("/api/v1/tariffs/", { method: "POST", body: JSON.stringify(body) });
        setNotice({ message: "أُنشئت التعرفة", severity: "success" });
      } else if (dialog.row) {
        await api(`/api/v1/tariffs/${dialog.row.tariff_id}`, { method: "PATCH", body: JSON.stringify(body) });
        setNotice({ message: "حُدّثت التعرفة", severity: "success" });
      }
      setDialog(null); reload();
    } catch (e) {
      const m = mapServerError(e, { duplicateMessage: "كود التعرفة مستخدم من قبل" });
      setFormError(m.formMessage); setFieldErrors(m.fieldErrors);
    } finally { setBusy(false); }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText("التعرفات")}</Typography>
        {canManage && <Button variant="contained" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة تعرفة")}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("الرمز")}</TableCell><TableCell>{i18nText("الاسم")}</TableCell><TableCell>{i18nText("رسم 1 فاز")}</TableCell><TableCell>{i18nText("رسم 3 فاز")}</TableCell><TableCell>{i18nText("فعّالة")}</TableCell>
            <TableCell>{i18nText("إجراءات")}</TableCell>
          </TableRow></TableHead>
          <TableBody>
            {rows.map((t) => (
              <TableRow key={t.tariff_id}>
                <TableCell dir="ltr" style={{ textAlign: "right" }}>{t.tariff_code}</TableCell>
                <TableCell>{t.tariff_name}</TableCell>
                <TableCell>{t.fixed_fee_1phase}</TableCell>
                <TableCell>{t.fixed_fee_3phase}</TableCell>
                <TableCell><Chip size="small" label={t.is_active ? "نعم" : "لا"} color={t.is_active ? "success" : "default"} /></TableCell>
                <TableCell>
                  <Button size="small" onClick={() => setSlabTariff(t)}>{i18nText("الشرائح")}</Button>
                  {canManage && <Button size="small" onClick={() => setDialog({ mode: "edit", row: t })}>{i18nText("تعديل")}</Button>}
                </TableCell>
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && <TableRow><TableCell colSpan={6}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>
      <FormDialog
        open={!!dialog}
        title={dialog?.mode === "create" ? "إضافة تعرفة" : "تعديل تعرفة"}
        fields={TARIFF_FIELDS(stations, dialog?.mode === "edit", !!dialog?.row?.is_active)}
        initialValues={dialog?.row ? {
          tariff_code: dialog.row.tariff_code, tariff_name: dialog.row.tariff_name, pricing_type: dialog.row.pricing_type,
          station_id: dialog.row.station_id ?? "", fixed_fee_1phase: dialog.row.fixed_fee_1phase,
          fixed_fee_3phase: dialog.row.fixed_fee_3phase, other_fixed_fees: dialog.row.other_fixed_fees ?? "",
          effective_from: dialog.row.effective_from ?? "", effective_to: dialog.row.effective_to ?? "",
          is_active: dialog.row.is_active === true,
        } : { is_active: true }}
        busy={busy} formError={formError} fieldErrors={fieldErrors}
        onSubmit={submit} onClose={() => setDialog(null)}
      />
      {slabTariff && <SlabEditor tariff={slabTariff} canManage={canManage} onClose={() => setSlabTariff(null)} />}
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}

function SlabEditor({ tariff, canManage, onClose }: { tariff: Tariff; canManage: boolean; onClose: () => void }) {
  const { rows: slabs, reload } = useResourceList<Slab>(`/api/v1/tariffs/${tariff.tariff_id}/slabs`);
  const [dialog, setDialog] = useState<{ mode: "create" | "edit" | "delete"; row?: Slab } | null>(null);
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");
  const [notice, setNotice] = useState<Notice | null>(null);
  const [previewKwh, setPreviewKwh] = useState("");

  const sorted = useMemo(() => [...slabs].sort((a, b) => a.slab_order - b.slab_order), [slabs]);
  const slabInputs: SlabInput[] = sorted.map((s) => ({ from_kwh: s.from_kwh, to_kwh: s.to_kwh, price_per_kwh: s.price_per_kwh }));
  const validationErrors = useMemo(() => (sorted.length ? validateSlabs(slabInputs) : []), [sorted]); // eslint-disable-line
  const preview = useMemo(() => {
    const kwh = Number(previewKwh);
    if (!previewKwh || isNaN(kwh) || kwh < 0 || validationErrors.length) return null;
    return calcBill(slabInputs, kwh);
  }, [previewKwh, validationErrors]); // eslint-disable-line

  async function submit(values: FormValues) {
    if (!dialog) return;
    setBusy(true); setFormError("");
    try {
      if (dialog.mode === "delete" && dialog.row) {
        await api(`/api/v1/tariffs/slabs/${dialog.row.slab_id}`, { method: "DELETE" });
        setNotice({ message: "حُذفت الشريحة", severity: "success" });
      } else {
        const body: Record<string, unknown> = {
          slab_order: dialog.mode === "create" ? sorted.length + 1 : dialog.row!.slab_order,
          from_kwh: values.from_kwh,
          price_per_kwh: values.price_per_kwh,
        };
        const to = (values.to_kwh as string) ?? "";
        if (to !== "") body.to_kwh = to;
        if (dialog.mode === "create") {
          await api(`/api/v1/tariffs/${tariff.tariff_id}/slabs`, { method: "POST", body: JSON.stringify(body) });
          setNotice({ message: "أُضيفت الشريحة", severity: "success" });
        } else if (dialog.row) {
          await api(`/api/v1/tariffs/slabs/${dialog.row.slab_id}`, { method: "PATCH", body: JSON.stringify(body) });
          setNotice({ message: "حُدّثت الشريحة", severity: "success" });
        }
      }
      setDialog(null); reload();
    } catch (e) {
      setFormError(mapServerError(e, { duplicateMessage: "النطاق يتداخل أو الترتيب مكرر" }).formMessage);
    } finally { setBusy(false); }
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="md">
      <DialogTitle>شرائح التعرفة: {tariff.tariff_name}</DialogTitle>
      <DialogContent>
        {validationErrors.length > 0 && (
          <Alert severity="warning" sx={{ mb: 2 }}>{validationErrors.map((e) => <div key={e}>{e}</div>)}</Alert>
        )}
        <Table size="small">
          <TableHead><TableRow>
            <TableCell>{i18nText("الترتيب")}</TableCell><TableCell>{i18nText("من (شامل)")}</TableCell><TableCell>{i18nText("إلى (غير شامل)")}</TableCell><TableCell>{i18nText("السعر/kWh")}</TableCell>
            {canManage && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {sorted.map((s) => (
              <TableRow key={s.slab_id}>
                <TableCell>{s.slab_order}</TableCell>
                <TableCell>{s.from_kwh}</TableCell>
                <TableCell>{s.to_kwh ?? "بلا سقف"}</TableCell>
                <TableCell>{s.price_per_kwh}</TableCell>
                {canManage && (
                  <TableCell>
                    <Button size="small" onClick={() => setDialog({ mode: "edit", row: s })}>{i18nText("تعديل")}</Button>
                    <Button size="small" color="error" onClick={() => setDialog({ mode: "delete", row: s })}>{i18nText("حذف")}</Button>
                  </TableCell>
                )}
              </TableRow>
            ))}
            {sorted.length === 0 && <TableRow><TableCell colSpan={5}>{i18nText("لا شرائح بعد")}</TableCell></TableRow>}
          </TableBody>
        </Table>
        {canManage && <Button sx={{ mt: 1 }} variant="outlined" onClick={() => setDialog({ mode: "create" })}>{i18nText("إضافة شريحة")}</Button>}

        <Typography variant="subtitle1" sx={{ mt: 3, mb: 1 }}>{i18nText("معاينة الحساب")}</Typography>
        <TextField size="small" label={i18nText("الاستهلاك kWh")} type="number" value={previewKwh}
          onChange={(e) => setPreviewKwh(e.target.value)} inputProps={{ dir: "ltr" }} />
        {preview && (
          <Table size="small" sx={{ mt: 1 }}>
            <TableHead><TableRow><TableCell>{i18nText("الشريحة")}</TableCell><TableCell>kWh</TableCell><TableCell>{i18nText("السعر")}</TableCell><TableCell>{i18nText("المبلغ")}</TableCell></TableRow></TableHead>
            <TableBody>
              {preview.lines.map((l) => (
                <TableRow key={l.from}>
                  <TableCell dir="ltr" style={{ textAlign: "right" }}>{l.from} - {l.to ?? "∞"}</TableCell>
                  <TableCell>{l.kwh}</TableCell><TableCell>{l.price}</TableCell><TableCell>{l.amount.toFixed(2)}</TableCell>
                </TableRow>
              ))}
              <TableRow><TableCell colSpan={3}><b>{i18nText("إجمالي الطاقة")}</b></TableCell><TableCell><b>{preview.energy.toFixed(2)}</b></TableCell></TableRow>
              <TableRow><TableCell colSpan={3}>{i18nText("الرسم الثابت (1 فاز)")}</TableCell><TableCell>{tariff.fixed_fee_1phase}</TableCell></TableRow>
            </TableBody>
          </Table>
        )}

        <FormDialog
          open={!!dialog}
          title={dialog?.mode === "create" ? "إضافة شريحة" : dialog?.mode === "edit" ? "تعديل شريحة" : "تأكيد حذف الشريحة"}
          fields={dialog?.mode === "delete" ? [] : [
            { name: "from_kwh", label: "من kWh (شامل)", type: "money" as const, required: true },
            { name: "to_kwh", label: "إلى kWh (غير شامل؛ فارغ = بلا سقف)", type: "money" as const },
            { name: "price_per_kwh", label: "السعر لكل kWh", type: "money" as const, required: true },
          ]}
          initialValues={dialog?.row ? {
            from_kwh: dialog.row.from_kwh, to_kwh: dialog.row.to_kwh ?? "", price_per_kwh: dialog.row.price_per_kwh,
          } : {}}
          busy={busy} formError={formError}
          submitLabel={dialog?.mode === "delete" ? "حذف" : "حفظ"}
          onSubmit={submit} onClose={() => setDialog(null)}
        />
        <Notifier notice={notice} onClose={() => setNotice(null)} />
      </DialogContent>
    </Dialog>
  );
}
