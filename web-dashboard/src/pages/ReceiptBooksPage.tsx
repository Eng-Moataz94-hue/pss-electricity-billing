import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { useAuth } from "../auth";
import { Notifier, type Notice } from "../components/Notifier";
import { api, hasPermission } from "../lib/api";
import { fmtDateTimeAden } from "../lib/day4";
import { POLL_MS, useResourceList } from "../lib/useResourceList";
import { i18nText } from "../i18n";

interface ReceiptBook {
  book_id: string; station_id: string; user_id: string; series_code: string;
  from_no: number; to_no: number; last_used_no: number; status: string; issued_at: string | null;
}

export default function ReceiptBooksPage() {
  const { me } = useAuth();
  const canIssue = hasPermission(me, "payments.record");
  const books = useResourceList<ReceiptBook>("/api/v1/receipt-books/?limit=200", POLL_MS);
  const [open, setOpen] = useState(false);
  const [stationId, setStationId] = useState("");
  const [userId, setUserId] = useState("");
  const [seriesCode, setSeriesCode] = useState("");
  const [fromNo, setFromNo] = useState("");
  const [toNo, setToNo] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState<Notice | null>(null);

  const activeBooks = books.rows.filter((b) => b.status === "active" && b.last_used_no < b.to_no);
  const exhaustedBooks = books.rows.filter((b) => b.status !== "active" || b.last_used_no >= b.to_no);
  const availableReceipts = books.rows.reduce((sum, b) => sum + Math.max(0, b.to_no - Math.max(b.from_no - 1, b.last_used_no)), 0);
  const usedReceipts = books.rows.reduce((sum, b) => sum + Math.max(0, b.last_used_no - b.from_no + 1), 0);

  const reset = () => { setStationId(""); setUserId(""); setSeriesCode(""); setFromNo(""); setToNo(""); setError(""); };
  async function createBook() {
    setBusy(true); setError("");
    try {
      await api("/api/v1/receipt-books/", { method: "POST", body: JSON.stringify({
        station_id: stationId.trim(), user_id: userId.trim(), series_code: seriesCode.trim(),
        from_no: Number(fromNo), to_no: Number(toNo),
      }) });
      setOpen(false); reset(); books.reload();
      setNotice({ message: i18nText("تم إصدار دفتر الإيصالات"), severity: "success" });
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  return (
    <div className="receipt-books-page">
      <div className="page-heading">
        <div>
          <h1>{i18nText("دفاتر الإيصالات")}</h1>
          <div className="page-subtitle">{i18nText("تخصيص الدفاتر للمحصلين")}</div>
        </div>
        <div className="page-actions">
          <div className="dashboard-date">{i18nText("تحديث تلقائي كل 15 ثانية")}</div>
          {canIssue && <Button variant="contained" onClick={() => { reset(); setOpen(true); }}>{i18nText("إصدار دفتر إيصالات")}</Button>}
        </div>
      </div>

      <div className="module-metrics">
        <article className="module-metric"><span className="module-metric-label">{i18nText("إجمالي الدفاتر")}</span><strong>{books.rows.length}</strong><span className="module-metric-note">{i18nText("دفاتر إيصالات")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("الدفاتر النشطة")}</span><strong className="module-tone-success">{activeBooks.length}</strong><span className="module-metric-note">{i18nText("صالحة لإصدار إيصالات جديدة")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("إيصالات متاحة")}</span><strong>{availableReceipts.toLocaleString()}</strong><span className="module-metric-note">{i18nText("أرقام لم تُستخدم بعد")}</span></article>
        <article className="module-metric"><span className="module-metric-label">{i18nText("دفاتر مستنفدة")}</span><strong className={exhaustedBooks.length ? "module-tone-warning" : ""}>{exhaustedBooks.length}</strong><span className="module-metric-note">{i18nText("إيصالات مستخدمة")}: {usedReceipts.toLocaleString()}</span></article>
      </div>

      {books.error && <Alert severity="error" sx={{ mb: 2 }}>{books.error}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small" sx={{ minWidth: 980 }}>
          <TableHead><TableRow>
            <TableCell>{i18nText("السلسلة")}</TableCell><TableCell>{i18nText("المحطة")}</TableCell><TableCell>{i18nText("المحصّل")}</TableCell>
            <TableCell>{i18nText("نطاق الأرقام")}</TableCell><TableCell>{i18nText("آخر رقم مستخدم")}</TableCell>
            <TableCell>{i18nText("المتبقي في الدفتر")}</TableCell><TableCell>{i18nText("الحالة")}</TableCell><TableCell>{i18nText("صدر في")}</TableCell>
          </TableRow></TableHead>
          <TableBody>
            {books.rows.map((book) => {
              const remaining = Math.max(0, book.to_no - Math.max(book.from_no - 1, book.last_used_no));
              const exhausted = book.status !== "active" || remaining === 0;
              return <TableRow key={book.book_id}>
                <TableCell dir="ltr" sx={{ fontWeight: 750 }}>{book.series_code}</TableCell>
                <TableCell dir="ltr">{book.station_id.slice(0, 8)}</TableCell>
                <TableCell dir="ltr">{book.user_id.slice(0, 8)}</TableCell>
                <TableCell dir="ltr">{book.from_no.toLocaleString()} – {book.to_no.toLocaleString()}</TableCell>
                <TableCell dir="ltr">{book.last_used_no < book.from_no ? "—" : book.last_used_no.toLocaleString()}</TableCell>
                <TableCell dir="ltr">{remaining.toLocaleString()}</TableCell>
                <TableCell><span className={exhausted ? "receipt-book-status exhausted" : "receipt-book-status active"}>{i18nText(exhausted ? "مستنفد" : "نشط")}</span></TableCell>
                <TableCell dir="ltr">{fmtDateTimeAden(book.issued_at)}</TableCell>
              </TableRow>;
            })}
            {!books.loading && books.rows.length === 0 && <TableRow><TableCell colSpan={8}>{i18nText("لا توجد دفاتر إيصالات")}</TableCell></TableRow>}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={open} onClose={() => !busy && setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{i18nText("إصدار دفتر إيصالات")}</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>{i18nText("أدخل بيانات المحطة والمحصّل ونطاق أرقام الإيصالات.")}</Typography>
          {error && <Alert severity="error" sx={{ mb: 1 }}>{error}</Alert>}
          <TextField fullWidth margin="dense" label={i18nText("معرّف المحطة")} value={stationId} onChange={(e) => setStationId(e.target.value)} required />
          <TextField fullWidth margin="dense" label={i18nText("معرّف المحصّل")} value={userId} onChange={(e) => setUserId(e.target.value)} required />
          <TextField fullWidth margin="dense" label={i18nText("رمز السلسلة")} value={seriesCode} onChange={(e) => setSeriesCode(e.target.value)} required inputProps={{ dir: "ltr" }} />
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <TextField margin="dense" type="number" label={i18nText("من رقم")} value={fromNo} onChange={(e) => setFromNo(e.target.value)} required inputProps={{ min: 0, dir: "ltr" }} />
            <TextField margin="dense" type="number" label={i18nText("إلى رقم")} value={toNo} onChange={(e) => setToNo(e.target.value)} required inputProps={{ min: 1, dir: "ltr" }} />
          </div>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)} disabled={busy}>{i18nText("إلغاء")}</Button>
          <Button variant="contained" onClick={() => void createBook()} disabled={busy || !stationId.trim() || !userId.trim() || !seriesCode.trim() || fromNo === "" || toNo === ""}>{i18nText("إصدار الدفتر")}</Button>
        </DialogActions>
      </Dialog>
      <Notifier notice={notice} onClose={() => setNotice(null)} />
    </div>
  );
}
