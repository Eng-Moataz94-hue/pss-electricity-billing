import {
  Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Paper, Table, TableBody,
  TableCell, TableContainer, TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../auth";
import { api, hasPermission } from "../lib/api";
import { formatDate, formatMoney } from "../lib/format";
import { buildBody, missingRequired, type Column, type Field, type ResourceConfig, type Row } from "../resources";
import { i18nText } from "../i18n";

function cell(row: Row, col: Column): string {
  const v = row[col.key];
  if (col.kind === "money") return formatMoney(v as string);
  if (col.kind === "date") return formatDate(v as string);
  if (col.kind === "bool") return i18nText(v ? "نعم" : "لا");
  return v === null || v === undefined || v === "" ? "-" : i18nText(String(v));
}

interface FormTarget { title: string; path: string; fields: Field[] }

export default function ResourcePage({ config }: { config: ResourceConfig }) {
  const { me } = useAuth();
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState<FormTarget | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");

  const load = useCallback(() => {
    setLoading(true); setError("");
    api<Row[]>(config.endpoint).then(setRows).catch((e: Error) => setError(e.message)).finally(() => setLoading(false));
  }, [config.endpoint]);
  useEffect(load, [load]);

  async function submit() {
    if (!form) return;
    const missing = missingRequired(form.fields, values);
    if (missing.length) { setFormError(`حقول مطلوبة: ${missing.join("، ")}`); return; }
    try {
      await api(form.path, { method: "POST", body: JSON.stringify(buildBody(form.fields, values)) });
      setForm(null); setValues({}); setFormError(""); load();
    } catch (e) { setFormError((e as Error).message); }
  }

  const open = (t: FormTarget) => { setValues({}); setFormError(""); setForm(t); };
  const create = config.create && hasPermission(me, config.create.permission) ? config.create : null;

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <Typography variant="h5">{i18nText(config.title)}</Typography>
        {create && <Button variant="contained" onClick={() => open({ title: create.label, path: create.path, fields: create.fields })}>{i18nText(create.label)}</Button>}
      </div>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead><TableRow>
            {config.columns.map((c) => <TableCell key={c.key}>{i18nText(c.label)}</TableCell>)}
            {config.actions && <TableCell>{i18nText("إجراءات")}</TableCell>}
          </TableRow></TableHead>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={String(row[config.idKey])}>
                {config.columns.map((c) => <TableCell key={c.key}>{cell(row, c)}</TableCell>)}
                {config.actions && (
                  <TableCell>
                    {config.actions.filter((a) => hasPermission(me, a.permission) && (!a.show || a.show(row))).map((a) => (
                      <Button key={i18nText(a.label)} size="small" onClick={() => open({ title: a.label, path: a.path(row), fields: a.fields ?? [] })}>{a.label}</Button>
                    ))}
                  </TableCell>
                )}
              </TableRow>
            ))}
            {!loading && rows.length === 0 && !error && (
              <TableRow><TableCell colSpan={config.columns.length + 1}>{i18nText("لا توجد بيانات")}</TableCell></TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      <Dialog open={!!form} onClose={() => setForm(null)} fullWidth maxWidth="sm">
        <DialogTitle>{i18nText(form?.title ?? "")}</DialogTitle>
        <DialogContent>
          {formError && <Alert severity="error" sx={{ mb: 1 }}>{formError}</Alert>}
          {form?.fields.map((f) => (
            <TextField key={f.name} label={f.label} type={f.type === "number" ? "number" : "text"} fullWidth margin="dense"
              value={values[f.name] ?? ""} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })} required={f.required} />
          ))}
          {form && form.fields.length === 0 && <Typography>{i18nText("تأكيد الإجراء؟")}</Typography>}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setForm(null)}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" onClick={submit}>{i18nText("تأكيد")}</Button>
        </DialogActions>
      </Dialog>
    </div>
  );
}
