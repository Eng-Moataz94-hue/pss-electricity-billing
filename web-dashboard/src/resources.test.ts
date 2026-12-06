import { describe, expect, it } from "vitest";
import { RESOURCES, buildBody, missingRequired } from "./resources";

describe("resources", () => {
  const f = [{ name: "a", label: "A", required: true }, { name: "n", label: "N", type: "number" as const }, { name: "o", label: "O" }];
  it("builds body with numbers and drops empty", () => {
    expect(buildBody(f, { a: " x ", n: "5", o: "" })).toEqual({ a: "x", n: 5 });
  });
  it("finds missing required", () => {
    expect(missingRequired(f, { a: " " })).toEqual(["A"]);
    expect(missingRequired(f, { a: "v" })).toEqual([]);
  });
  it("slugs are unique and endpoints are api paths", () => {
    const slugs = RESOURCES.map((r) => r.slug);
    expect(new Set(slugs).size).toBe(slugs.length);
    RESOURCES.forEach((r) => expect(r.endpoint.startsWith("/api/v1/")).toBe(true));
  });
});
