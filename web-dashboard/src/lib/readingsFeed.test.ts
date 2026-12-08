import { describe, expect, it } from "vitest";
import { FEED_LIMIT, pickLatestReadings } from "./readingsFeed";

describe("pickLatestReadings (G2)", () => {
  const rows = [
    { recorded_at: "2026-12-01T10:00:00+03:00" },
    { recorded_at: "2026-12-03T10:00:00+03:00" },
    { recorded_at: "2026-12-02T10:00:00+03:00" },
    { recorded_at: null },
  ];
  it("sorts newest first and keeps nulls last", () => {
    expect(pickLatestReadings(rows).map((r) => r.recorded_at)).toEqual([
      "2026-12-03T10:00:00+03:00",
      "2026-12-02T10:00:00+03:00",
      "2026-12-01T10:00:00+03:00",
      null,
    ]);
  });
  it("caps at FEED_LIMIT (8)", () => {
    const many = Array.from({ length: 12 }, (_, i) => ({ recorded_at: `2026-12-0${i % 10}T00:00:00+03:00` }));
    expect(pickLatestReadings(many)).toHaveLength(FEED_LIMIT);
    expect(FEED_LIMIT).toBe(8);
  });
});
