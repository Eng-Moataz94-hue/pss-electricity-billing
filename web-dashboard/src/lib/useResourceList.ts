// جلب قائمة مورد وإعادة تحميلها. pollMs: استعلام دوري صامت (Polling) بلا وميض تحميل (5-F1).
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";

export const POLL_MS = 15000; // قرار 5-F1: 10 إلى 15 ثانية؛ Polling بدل Realtime للبساطة وبدون RLS.

export function useResourceList<T = Record<string, unknown>>(endpoint: string, pollMs?: number) {
  const [rows, setRows] = useState<T[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatedAt, setUpdatedAt] = useState<number | null>(null);
  const first = useRef(true);
  const fetchNow = useCallback((silent: boolean) => {
    if (!silent) { setLoading(true); setError(""); }
    api<T[]>(endpoint).then((r) => { setRows(r); setError(""); setUpdatedAt(Date.now()); })
      .catch((e: Error) => { if (!silent) setError(e.message); })
      .finally(() => { if (!silent) setLoading(false); });
  }, [endpoint]);
  const reload = useCallback(() => fetchNow(false), [fetchNow]);
  useEffect(() => { first.current = true; fetchNow(false); }, [fetchNow]);
  useEffect(() => {
    if (!pollMs) return;
    const id = window.setInterval(() => { if (!document.hidden) fetchNow(true); }, pollMs);
    return () => window.clearInterval(id);
  }, [pollMs, fetchNow]);
  return { rows, loading, error, reload, updatedAt };
}
