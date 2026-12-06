import { describe, expect, it } from "vitest";
import { toCsv } from "./csv";

describe("csv", () => {
  it("quotes cells, escapes quotes, keeps Arabic and CRLF rows", () => {
    const out = toCsv(["الاسم", "المبلغ"], [["أحمد \"أبو علي\"", "14750.00"], ["x,y", null]]);
    expect(out).toBe('"الاسم","المبلغ"\r\n"أحمد ""أبو علي""","14750.00"\r\n"x,y",""');
  });
  it("neutralises spreadsheet formulas but keeps negative numbers", () => {
    expect(toCsv(["a"], [["=SUM(A1)"], ["-5"], ["+cmd"]])).toBe('"a"\r\n"\'=SUM(A1)"\r\n"-5"\r\n"\'+cmd"');
  });
});
