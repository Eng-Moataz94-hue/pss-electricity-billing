// D4: إشعار نجاح موحد بعد الحفظ.
import { Alert, Snackbar } from "@mui/material";

export interface Notice { message: string; severity: "success" | "error" | "info" }

export function Notifier({ notice, onClose }: { notice: Notice | null; onClose: () => void }) {
  return (
    <Snackbar open={!!notice} autoHideDuration={3500} onClose={onClose} anchorOrigin={{ vertical: "bottom", horizontal: "center" }}>
      {notice ? <Alert severity={notice.severity} onClose={onClose}>{notice.message}</Alert> : <span />}
    </Snackbar>
  );
}
