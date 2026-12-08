// G1: عدّاد التنبيهات المفتوحة للقائمة الجانبية — استقصاء كل 30 ثانية والصفحة ظاهرة فقط.
import { useEffect, useState } from "react";
import { api } from "./api";

export interface OpenAlertRow {
  is_resolved: boolean | null;
}

/** التنبيه غير المحلول = is_resolved يساوي false أو null (نفس منطق الرئيسية). */
export function countOpenAlerts(rows: OpenAlertRow[]): number {
  return rows.filter((row) => !row.is_resolved).length;
}

export const OPEN_ALERTS_POLL_MS = 30000;

/**
 * يجلب التنبيهات غير المحلولة عبر GET /api/v1/alerts/ الحالي
 * (النطاق يفرضه الخادم بـ scoped_station_ids). لا يُحدَّث أثناء إخفاء التبويب،
 * وعند الخطأ يُبقي آخر عدد معروف (0 = بلا شارة).
 */
export function useOpenAlertsCount(enabled: boolean): number {
  const [count, setCount] = useState(0);
  useEffect(() => {
    if (!enabled) {
      setCount(0);
      return;
    }
    let alive = true;
    async function load() {
      if (document.hidden) return;
      try {
        const rows = await api<OpenAlertRow[]>("/api/v1/alerts/?is_resolved=false&limit=200");
        if (alive) setCount(countOpenAlerts(rows));
      } catch {
        // صامت: نُبقي آخر عدد معروف بدل وميض الشارة.
      }
    }
    void load();
    const id = window.setInterval(() => { void load(); }, OPEN_ALERTS_POLL_MS);
    return () => { alive = false; window.clearInterval(id); };
  }, [enabled]);
  return count;
}
