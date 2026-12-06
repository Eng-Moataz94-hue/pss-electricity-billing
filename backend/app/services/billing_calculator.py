"""Pure billing computation: slab allocation and invoice totals.

No database access here; everything is computed from the tariff, its ordered
slabs and the consumed kWh so the money math is unit-testable in isolation.
All money values are Decimal, never float.
"""
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class SlabInput:
    slab_order: int
    from_kwh: Decimal
    to_kwh: Decimal | None
    price_per_kwh: Decimal


@dataclass
class SlabCharge:
    slab_order: int
    from_kwh: Decimal
    to_kwh: Decimal | None
    kwh: Decimal
    price_per_kwh: Decimal
    amount: Decimal


@dataclass
class InvoiceComputation:
    consumed_kwh: Decimal
    slabs: list = field(default_factory=list)
    energy_charge: Decimal = Decimal("0")
    fixed_service_charge: Decimal = Decimal("0")
    extra_fines_or_services: Decimal = Decimal("0")
    previous_balance: Decimal = Decimal("0")
    discount_amount: Decimal = Decimal("0")
    total_amount: Decimal = Decimal("0")


def compute_slab_charges(consumed_kwh: Decimal, slabs: list) -> list:
    """Split consumption across ordered slabs. Ranges are [from_kwh, to_kwh)."""
    charges = []
    for slab in sorted(slabs, key=lambda s: s.slab_order):
        if consumed_kwh <= slab.from_kwh:
            break
        upper = slab.to_kwh if slab.to_kwh is not None else consumed_kwh
        kwh = min(consumed_kwh, upper) - slab.from_kwh
        if kwh <= 0:
            continue
        charges.append(SlabCharge(
            slab_order=slab.slab_order,
            from_kwh=slab.from_kwh,
            to_kwh=slab.to_kwh,
            kwh=kwh,
            price_per_kwh=slab.price_per_kwh,
            amount=kwh * slab.price_per_kwh,
        ))
    return charges


def compute_invoice(
    consumed_kwh: Decimal,
    slabs: list,
    phase_type: str | None,
    fixed_fee_1phase: Decimal,
    fixed_fee_3phase: Decimal,
    other_fixed_fees: Decimal | None = None,
    extra_fines_or_services: Decimal | None = None,
    previous_balance: Decimal | None = None,
    discount_amount: Decimal | None = None,
) -> InvoiceComputation:
    if consumed_kwh < 0:
        raise ValueError("consumed_kwh cannot be negative")
    charges = compute_slab_charges(consumed_kwh, slabs)
    energy = sum((charge.amount for charge in charges), Decimal("0"))

    is_three_phase = bool(phase_type) and "3" in phase_type
    fixed = fixed_fee_3phase if is_three_phase else fixed_fee_1phase
    if other_fixed_fees:
        fixed = fixed + other_fixed_fees

    extra = extra_fines_or_services or Decimal("0")
    previous = previous_balance or Decimal("0")
    discount = discount_amount or Decimal("0")
    total = energy + fixed + extra + previous - discount
    if total < 0:
        total = Decimal("0")

    return InvoiceComputation(
        consumed_kwh=consumed_kwh,
        slabs=charges,
        energy_charge=energy,
        fixed_service_charge=fixed,
        extra_fines_or_services=extra,
        previous_balance=previous,
        discount_amount=discount,
        total_amount=total,
    )
