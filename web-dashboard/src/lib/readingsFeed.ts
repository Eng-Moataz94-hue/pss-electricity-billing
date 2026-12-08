// G2: منطق بطاقة «آخر القراءات الواردة» — اختيار الأحدث أولًا وتحديث كل 10 ثوانٍ.
export const FEED_POLL_MS = 10000;
export const FEED_LIMIT = 8;

export interface FeedReading {
  recorded_at: string | null;
}

/** أحدث القراءات أولًا (حسب recorded_at تنازليًا) حتى حد n — الأصل يعود للخادم مرتّبًا. */
export function pickLatestReadings<T extends FeedReading>(rows: T[], n: number = FEED_LIMIT): T[] {
  return [...rows]
    .sort((a, b) => Date.parse(b.recorded_at ?? "0") - Date.parse(a.recorded_at ?? "0"))
    .slice(0, n);
}
