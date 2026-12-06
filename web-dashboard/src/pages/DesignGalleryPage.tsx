import { i18nText } from "../i18n";
// معرض نظام التصميم «غرفة التشغيل»: كل مكوّن بكل حالاته على بيانات واقعية. صفحة مرجعية للمطورين.
import { Alert, Button, Card, CardContent, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Divider, Grid, MenuItem, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { colors, radius, space, typeScale } from "../design/tokens";
import { LogoMark } from "../design/LogoMark";

const SWATCHES: [string, string, string][] = [
  ["brand", colors.brand, "6.07"], ["brandHover", colors.brandHover, "8.39"], ["text", colors.text, "15.81"],
  ["textSecondary", colors.textSecondary, "5.18"], ["success", colors.success, "5.69"], ["warningText", colors.warningText, "4.73"],
  ["warning (مؤشر كبير فقط)", colors.warning, "3.59"], ["danger", colors.danger, "5.44"], ["info", colors.info, "6.94"],
  ["sidebar", colors.sidebar, "خلفية"], ["sidebarActive", colors.sidebarActive, "5.38 على الداكن"], ["border (زخرفي)", colors.border, "1.29"],
];

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Paper sx={{ p: 2, mb: 2 }}>
      <Typography variant="h3" sx={{ mb: 1.5 }}>{title}</Typography>
      {children}
    </Paper>
  );
}

export default function DesignGalleryPage() {
  const [open, setOpen] = useState(false);
  return (
    <div>
      <Typography variant="h2" sx={{ mb: 0.5 }}>{i18nText("نظام التصميم — غرفة التشغيل")}</Typography>
      <Typography color="text.secondary" sx={{ mb: 2 }}>{i18nText("مرجع حي لكل الرموز والمكوّنات. كل لون معنّى يقترن بنص أو أيقونة.")}</Typography>

      <Section title={i18nText("الألوان (التباين محسوب WCAG 2.2)")}>
        <Grid container spacing={1}>
          {SWATCHES.map(([name, hex, ratio]) => (
            <Grid item key={name} xs={6} md={2}>
              <div style={{ background: hex, borderRadius: radius.md, height: 56, border: `1px solid ${colors.border}` }} />
              <Typography variant="caption" component="div">{name}</Typography>
              <Typography variant="caption" color="text.secondary" component="div" dir="ltr">{hex} · {ratio}</Typography>
            </Grid>
          ))}
        </Grid>
      </Section>

      <Section title={i18nText("الطباعة (IBM Plex Sans Arabic)")}>
        <Typography sx={{ fontSize: typeScale.metric.fontSize, fontWeight: 700, lineHeight: 1.2, fontVariantNumeric: "tabular-nums" }}>{i18nText("41,850 ريال")}</Typography>
        <Typography variant="h2">{i18nText("عنوان رئيسي 24 — محطة إب IBB-01")}</Typography>
        <Typography variant="h3">{i18nText("عنوان مقطع 20 — آخر القراءات")}</Typography>
        <Typography variant="subtitle1">{i18nText("عنوان فرعي 16 — بيانات المشترك")}</Typography>
        <Typography variant="body1">{i18nText("نص أساسي 14: قراءة العداد MTR-0003 لهذه الدورة 362.93 kWh ضمن الشريحة الأولى.")}</Typography>
        <Typography variant="body2" color="text.secondary">{i18nText("نص ثانوي 13: سُجلت القراءة آليًا عبر MQTT.")}</Typography>
        <Typography variant="caption" color="text.secondary" component="div">{i18nText("تسمية 12: آخر تحديث قبل 12 ثانية")}</Typography>
      </Section>

      <Section title={i18nText("الأزرار")}>
        <div style={{ display: "flex", gap: space[3], flexWrap: "wrap" }}>
          <Button variant="contained">{i18nText("حفظ")}</Button>
          <Button variant="outlined">{i18nText("تصدير CSV")}</Button>
          <Button variant="text">{i18nText("إلغاء")}</Button>
          <Button variant="contained" color="error">{i18nText("فصل التيار")}</Button>
          <Button variant="contained" disabled>{i18nText("معطّل")}</Button>
          <Button variant="outlined" size="small">{i18nText("إجراء صغير")}</Button>
        </div>
      </Section>

      <Section title={i18nText("الحقول")}>
        <Grid container spacing={2}>
          <Grid item xs={12} md={4}><TextField fullWidth label={i18nText("اسم المشترك")} defaultValue="أحمد محمد الحميري" /></Grid>
          <Grid item xs={12} md={4}><TextField fullWidth label={i18nText("القراءة الحالية kWh")} defaultValue="362.93" inputProps={{ dir: "ltr" }} /></Grid>
          <Grid item xs={12} md={4}><TextField select fullWidth label={i18nText("المحطة")} defaultValue="ibb"><MenuItem value="ibb">{i18nText("محطة إب IBB-01")}</MenuItem></TextField></Grid>
          <Grid item xs={12} md={4}><TextField fullWidth label={i18nText("حقل بخطأ")} error helperText={i18nText("القراءة أقل من القراءة السابقة")} defaultValue="100" /></Grid>
        </Grid>
      </Section>

      <Section title={i18nText("الحالات (رقائق)")}>
        <div style={{ display: "flex", gap: space[3], flexWrap: "wrap" }}>
          <Chip color="error" label={i18nText("عالية")} /><Chip color="warning" label={i18nText("متوسطة")} /><Chip color="info" label={i18nText("منخفضة")} />
          <Chip color="success" label={i18nText("محلول")} /><Chip label={i18nText("مفتوح")} /><Chip color="warning" label={i18nText("استثنائية")} size="small" />
        </div>
      </Section>

      <Section title={i18nText("التنبيهات")}>
        <Alert severity="error" sx={{ mb: 1 }}>{i18nText("تراجع في قراءة العداد SIM-MTR-0003 — مشتبه تلاعب أو استبدال.")}</Alert>
        <Alert severity="warning" sx={{ mb: 1 }}>{i18nText("العداد MTR-0001 صامت: لا رسائل منذ أكثر من دقيقتين.")}</Alert>
        <Alert severity="success" sx={{ mb: 1 }}>{i18nText("سُجلت الدفعة بنجاح.")}</Alert>
        <Alert severity="info">{i18nText("يُحدَّث هذا الجدول تلقائيًا كل 12 ثانية.")}</Alert>
      </Section>

      <Section title={i18nText("جدول نموذجي")}>
        <TableContainer component={Paper} variant="outlined">
          <Table size="small">
            <TableHead><TableRow><TableCell>{i18nText("العداد")}</TableCell><TableCell>{i18nText("القراءة kWh")}</TableCell><TableCell>{i18nText("المبلغ")}</TableCell><TableCell>{i18nText("الحالة")}</TableCell></TableRow></TableHead>
            <TableBody>
              <TableRow hover><TableCell dir="ltr" style={{ textAlign: "right" }}>MTR-0001</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>362.93</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>{i18nText("2,900 ريال")}</TableCell><TableCell><Chip color="success" label={i18nText("مدفوعة")} size="small" /></TableCell></TableRow>
              <TableRow hover><TableCell dir="ltr" style={{ textAlign: "right" }}>MTR-0002</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>457.37</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>{i18nText("41,850 ريال")}</TableCell><TableCell><Chip label={i18nText("صادرة")} size="small" /></TableCell></TableRow>
            </TableBody>
          </Table>
        </TableContainer>
      </Section>

      <Section title={i18nText("الحوار والعلامة")}>
        <div style={{ display: "flex", gap: space[4], alignItems: "center" }}>
          <Button variant="contained" onClick={() => setOpen(true)}>{i18nText("فتح حوار نموذجي")}</Button>
          <LogoMark size={40} fg={colors.sidebar} accent={colors.brand} />
          <Card sx={{ borderInlineStart: `3px solid ${colors.success}`, minWidth: 220 }}>
            <CardContent sx={{ py: 1.5, px: 2, "&:last-child": { pb: 1.5 } }}>
              <Typography variant="caption" color="text.secondary" component="div">{i18nText("عدادات متصلة")}</Typography>
              <Typography component="div" sx={{ fontSize: 30, fontWeight: 700, color: colors.success, fontVariantNumeric: "tabular-nums" }}>3</Typography>
              <Typography variant="caption" color="text.secondary" component="div">{i18nText("من أصل 3 عدادات")}</Typography>
            </CardContent>
          </Card>
        </div>
        <Dialog open={open} onClose={() => setOpen(false)} fullWidth maxWidth="xs">
          <DialogTitle>{i18nText("تسجيل دفعة")}</DialogTitle>
          <DialogContent><TextField fullWidth margin="dense" label={i18nText("المبلغ (ريال)")} defaultValue="2,900" inputProps={{ dir: "ltr" }} /></DialogContent>
          <DialogActions><Button onClick={() => setOpen(false)}>{i18nText("إلغاء")}</Button><Button variant="contained" onClick={() => setOpen(false)}>{i18nText("تأكيد")}</Button></DialogActions>
        </Dialog>
      </Section>

      <Divider sx={{ my: 2 }} />
      <Typography variant="caption" color="text.secondary">{i18nText("المصدر: src/design/tokens.ts وtheme.ts — هذه الصفحة تعرض الرموز كما هي، بلا تنسيق خاص.")}</Typography>
    </div>
  );
}
