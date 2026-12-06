// منطق الشرائح والمعاينة (H2/H3/H5) — دوال خالصة قابلة للاختبار.
// المبالغ تُحسب بأرقام صحيحة قدر الإمكان؛ الإدخال نصوص تُحوَّل عبر Number بعد تحقق الصيغة.

export interface SlabInput { from_kwh: string; to_kwh: string | null; price_per_kwh: string }

export function validateSlabs(slabs: SlabInput[]): string[] {
  const errors: string[] = [];
  if (slabs.length === 0) return ["أضف شريحة واحدة على الأقل"];
  const num = (s: string | null): number | null => {
    if (s === null || s === "") return null;
    if (!/^\d+(\.\d+)?$/.test(s.trim())) return NaN;
    return Number(s);
  };
  slabs.forEach((s, i) => {
    const from = num(s.from_kwh);
    const to = num(s.to_kwh);
    const price = num(s.price_per_kwh);
    if (from === null || isNaN(from)) errors.push(`الشريحة ${i + 1}: بداية غير صالحة`);
    if (price === null || isNaN(price) || price <= 0) errors.push(`الشريحة ${i + 1}: السعر يجب أن يكون أكبر من صفر`);
    if (to !== null && (isNaN(to) || (from !== null && !isNaN(from) && to <= from)))
      errors.push(`الشريحة ${i + 1}: النهاية يجب أن تكون أكبر من البداية`);
  });
  const first = num(slabs[0].from_kwh);
  if (first !== null && !isNaN(first) && first !== 0) errors.push("الشريحة الأولى يجب أن تبدأ من 0");
  for (let i = 1; i < slabs.length; i++) {
    const prevTo = num(slabs[i - 1].to_kwh);
    const from = num(slabs[i].from_kwh);
    if (prevTo === null) errors.push(`الشريحة ${i}: لا شريحة بعد الشريحة المفتوحة`);
    else if (from !== null && !isNaN(from) && !isNaN(prevTo) && from !== prevTo)
      errors.push(`الشريحة ${i + 1}: يجب أن تبدأ من ${prevTo} (بلا فجوات ولا تداخل)`);
  }
  const last = slabs[slabs.length - 1];
  if (num(last.to_kwh) !== null) errors.push("الشريحة الأخيرة يجب أن تكون بلا سقف");
  slabs.slice(0, -1).forEach((s, i) => {
    if (num(s.to_kwh) === null) errors.push(`الشريحة ${i + 1}: غير الأخيرة يجب أن يكون لها سقف`);
  });
  return errors;
}

export interface BillLine { from: number; to: number | null; kwh: number; price: number; amount: number }

export function calcBill(slabs: SlabInput[], kwh: number): { lines: BillLine[]; energy: number } {
  const lines: BillLine[] = [];
  let remaining = kwh;
  for (const s of slabs) {
    if (remaining <= 0) break;
    const from = Number(s.from_kwh);
    const to = s.to_kwh === null || s.to_kwh === "" ? null : Number(s.to_kwh);
    const price = Number(s.price_per_kwh);
    const width = to === null ? remaining : Math.min(remaining, to - from);
    if (width <= 0) continue;
    lines.push({ from, to, kwh: width, price, amount: width * price });
    remaining -= width;
  }
  return { lines, energy: lines.reduce((sum, l) => sum + l.amount, 0) };
}
