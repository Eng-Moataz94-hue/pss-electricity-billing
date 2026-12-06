// حد الأخطاء (6-D2): رسالة عربية بدل شاشة بيضاء عند خطأ غير متوقع في الواجهة.
import { Alert, Button } from "@mui/material";
import { Component, type ErrorInfo, type ReactNode } from "react";

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error("UI error", error.message, info.componentStack?.slice(0, 200)); }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div style={{ padding: 32 }}>
        <Alert severity="error" sx={{ mb: 2 }}>حدث خطأ غير متوقع في الواجهة. لم تُفقد أي بيانات محفوظة.</Alert>
        <Button variant="contained" onClick={() => window.location.assign("/")}>العودة إلى الرئيسية</Button>
      </div>
    );
  }
}
