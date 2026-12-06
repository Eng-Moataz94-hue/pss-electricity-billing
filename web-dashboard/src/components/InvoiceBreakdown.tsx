// جدول الشرائح والإجمالي (يستخدم في التفاصيل وفي الطباعة).
import { Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";
import { fmtAmount, fmtRiyal } from "../lib/day4";

export interface Slab { slab_order: number; from_kwh: string; to_kwh: string | null; kwh: string; price_per_kwh: string; amount: string }
export interface InvoiceLike {
  slabs_breakdown: Slab[]; energy_charge: string; fixed_service_charge: string; extra_fines_or_services: string | null;
  previous_balance: string | null; discount_amount: string | null; total_amount: string; consumed_kwh: string;
}

export function InvoiceBreakdown({ inv }: { inv: InvoiceLike }) {
  const row = (label: string, v: string | null) => (
    <TableRow><TableCell colSpan={3}>{label}</TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(v ?? "0")}</TableCell></TableRow>
  );
  return (
    <Table size="small" className="breakdown">
      <TableHead><TableRow><TableCell>الشريحة</TableCell><TableCell>الكمية kWh</TableCell><TableCell>السعر</TableCell><TableCell>المبلغ</TableCell></TableRow></TableHead>
      <TableBody>
        {inv.slabs_breakdown.map((s) => (
          <TableRow key={s.slab_order}>
            <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(s.from_kwh)} - {s.to_kwh === null ? "∞" : fmtAmount(s.to_kwh)}</TableCell>
            <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(s.kwh)}</TableCell>
            <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtAmount(s.price_per_kwh)}</TableCell>
            <TableCell dir="ltr" style={{ textAlign: "right" }}>{fmtRiyal(s.amount)}</TableCell>
          </TableRow>
        ))}
        {row("رسم الطاقة", inv.energy_charge)}
        {row("الرسم الثابت", inv.fixed_service_charge)}
        {inv.extra_fines_or_services && Number(inv.extra_fines_or_services) !== 0 ? row("غرامات / خدمات", inv.extra_fines_or_services) : null}
        {inv.previous_balance && Number(inv.previous_balance) !== 0 ? row("رصيد سابق", inv.previous_balance) : null}
        {inv.discount_amount && Number(inv.discount_amount) !== 0 ? row("خصم", inv.discount_amount) : null}
        <TableRow><TableCell colSpan={3}><b>الإجمالي</b></TableCell><TableCell dir="ltr" style={{ textAlign: "right" }}><b>{fmtRiyal(inv.total_amount)}</b></TableCell></TableRow>
      </TableBody>
    </Table>
  );
}
