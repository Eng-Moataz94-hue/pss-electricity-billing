// G1: استعلام دوري لعدد التنبيهات المفتوحة (Polling، بلا WebSocket) لشارة القائمة الجانبية.
// لا يُستدعى إلا عند امتلاك alerts.view؛ وأي فشل شبكي يُبقي آخر رقم معروف بصمت.
import { useEffect, useState } from "react";
import { api } from "./api";
import { OPEN_ALERTS_LIMIT, openAlertSummary, type AlertLite, type OpenAlertsSummary } from "./alerts";
import { POLL_MS } from "./useResourceList";

export function useOpenAlerts(enabled: boolean, pollMs: number = POLL_MS): OpenAlertsSummary {
  const [summary, setSummary] = useState<OpenAlertsSummary>({ count: 0, capped: false });
  useEffect(() => {
    if (!enabled) return;
    let alive = true;
    const load = () => {
      api<AlertLite[]>(`/api/v1/alerts/?limit=${OPEN_ALERTS_LIMIT}&is_resolved=false`)
        .then((rows) => { if (alive) setSummary(openAlertSummary(rows, OPEN_ALERTS_LIMIT)); })
        .catch(() => { /* يبقى آخر رقم معروف */ });
    };
    load();
    const id = window.setInterval(() => { if (!document.hidden) load(); }, pollMs);
    return () => { alive = false; window.clearInterval(id); };
  }, [enabled, pollMs]);
  return summary;
}
