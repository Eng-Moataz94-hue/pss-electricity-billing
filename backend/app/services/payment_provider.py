"""Payment provider interface.

Only manual cash collection is implemented. A real gateway (wallet, card) is out
of scope; a future provider would implement the same interface.
"""
import hashlib
from abc import ABC, abstractmethod
from decimal import Decimal


class PaymentProvider(ABC):
    method: str

    @abstractmethod
    def build_record(self, amount: Decimal) -> dict:
        """Provider specific payment columns."""


class CashProvider(PaymentProvider):
    method = "cash"

    def build_record(self, amount: Decimal) -> dict:
        return {"payment_method": self.method, "claim_status": "approved"}


def chain_hash(previous_hash: str | None, receipt_number: str, invoice_id, amount: Decimal, paid_at_iso: str) -> str:
    """Tamper-evident chain: each payment hash covers the previous one."""
    raw = "|".join([previous_hash or "GENESIS", receipt_number, str(invoice_id), str(amount), paid_at_iso])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
