// مكوّنات النماذج المشتركة (D1 وD2 وD6): حوار موحد + حقول موحدة.
// المبالغ تُخزَّن وتُرسَل نصًا (لا float). حقول الأكواد بمحاذاة LTR. الاتجاه العام RTL من الثيم.
import {
  Button, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle,
  FormControlLabel, MenuItem, Switch, TextField,
} from "@mui/material";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { colors } from "../design/tokens";
import { i18nText } from "../i18n";

export interface Option { value: string; label: string }

export interface FormField {
  name: string;
  label: string;
  type?: "text" | "code" | "number" | "money" | "select" | "switch" | "date";
  required?: boolean;
  options?: Option[];                 // ثابتة
  loadOptions?: () => Promise<Option[]>; // أو تُحمَّل من الـAPI (محطات، مناطق)
  disabled?: boolean;
  helperText?: string;
}

export type FormValues = Record<string, string | boolean>;

interface Props {
  open: boolean;
  title: string;
  fields: FormField[];
  initialValues?: FormValues;
  busy?: boolean;
  formError?: string;
  fieldErrors?: Record<string, string>;
  submitLabel?: string;
  onSubmit: (values: FormValues) => void;
  onClose: () => void;
  onValuesChange?: (values: FormValues) => void;
}

export function FormDialog(props: Props) {
  const [values, setValues] = useState<FormValues>({});
  const [options, setOptions] = useState<Record<string, Option[]>>({});

  // إعادة الضبط عند فتح الحوار فقط؛ الاعتماد على initialValues يمسح إدخال المستخدم عند أي إعادة رسم (مثل خطأ الحفظ).
  useEffect(() => {
    if (props.open) setValues(props.initialValues ?? {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [props.open]);

  useEffect(() => {
    if (!props.open) return;
    for (const f of props.fields) {
      if (f.type === "select" && f.loadOptions) {
        void f.loadOptions().then((opts) => setOptions((o) => ({ ...o, [f.name]: opts }))).catch(() => undefined);
      }
    }
  }, [props.open, props.fields]);

  const set = (name: string, v: string | boolean) =>
    setValues((s) => { const next = { ...s, [name]: v }; props.onValuesChange?.(next); return next; });

  return (
    <Dialog open={props.open} onClose={() => !props.busy && props.onClose()} fullWidth maxWidth="sm">
      <DialogTitle>{i18nText(props.title)}</DialogTitle>
      <DialogContent>
        {props.formError && <div role="alert" style={{ color: colors.danger, marginBottom: 8 }}>{props.formError}</div>}
        {props.fields.map((f) => {
          const err = props.fieldErrors?.[f.name];
          const common = {
            label: i18nText(f.label), fullWidth: true, margin: "dense" as const,
            required: f.required, disabled: f.disabled || props.busy,
            error: !!err, helperText: err ? i18nText(err) : f.helperText ? i18nText(f.helperText) : undefined,
          };
          if (f.type === "switch") {
            return (
              <FormControlLabel key={f.name} sx={{ mt: 1 }}
                control={<Switch checked={values[f.name] === true} onChange={(e) => set(f.name, e.target.checked)} disabled={f.disabled || props.busy} />}
                label={f.label} />
            );
          }
          if (f.type === "select") {
            const opts = f.options ?? options[f.name] ?? [];
            return (
              <TextField key={f.name} {...common} select value={(values[f.name] as string) ?? ""} onChange={(e) => set(f.name, e.target.value)}>
                {opts.map((o) => <MenuItem key={o.value} value={o.value}>{i18nText(o.label)}</MenuItem>)}
              </TextField>
            );
          }
          const inputType = f.type === "date" ? "date" : f.type === "number" ? "number" : "text";
          return (
            <TextField key={f.name} {...common} type={inputType}
              value={(values[f.name] as string) ?? ""}
              onChange={(e) => set(f.name, e.target.value)}
              InputLabelProps={f.type === "date" ? { shrink: true } : undefined}
              inputProps={f.type === "code" ? { dir: "ltr", style: { textAlign: "left" } } :
                f.type === "money" || f.type === "number" ? { inputMode: "decimal", dir: "ltr", style: { textAlign: "left" } } : undefined} />
          );
        })}
      </DialogContent>
      <DialogActions>
        <Button onClick={props.onClose} disabled={props.busy}>{i18nText("إلغاء")}</Button>
        <Button variant="contained" onClick={() => props.onSubmit(values)} disabled={props.busy}
          startIcon={props.busy ? <CircularProgress size={16} color="inherit" /> : undefined}>
          {i18nText(props.submitLabel ?? "حفظ")}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
