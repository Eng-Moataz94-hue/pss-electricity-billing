import uuid
from decimal import Decimal as D
from types import SimpleNamespace

import pytest

from app.exceptions.api import ConflictError
from app.schemas.payment import CashPaymentCreate
from app.services.payment_provider import chain_hash
from app.services.payment_service import PaymentService
from tests.test_phase5_core import make_context


class FakeInvoices:
    def __init__(self, inv):
        self.inv = inv

    def get_or_404(self, _):
        return self.inv

    def update(self, inv, values):
        for k, v in values.items():
            setattr(inv, k, v)
        return inv


class FakePayments:
    def __init__(self, paid=D("0")):
        self.paid = paid
        self.created = None

    def paid_total_for_invoice(self, _):
        return self.paid

    def last_hash_for_station(self, _):
        return None

    def allocation_for_payment(self, _):
        return None

    def create_with_allocation(self, values, invoice_id, allocated):
        self.created = (values, allocated)
        return SimpleNamespace(payment_id=uuid.uuid4(), **values)

    def commit(self):
        pass

    def refresh(self, _):
        pass


class FakeBooks:
    book = None

    def get_active_locked(self, station_id, user_id):
        return self.book


def svc(inv, paid=D("0")):
    s = PaymentService.__new__(PaymentService)
    from app.services.payment_provider import CashProvider
    s.repo, s.invoices, s.provider = FakePayments(paid), FakeInvoices(inv), CashProvider()
    s.books = FakeBooks()
    return s


def inv(status="issued", total="1000"):
    return SimpleNamespace(invoice_id=uuid.uuid4(), station_id=uuid.uuid4(), total_amount=D(total), status=status)


CTX = make_context(is_super_admin=True)


def test_full_payment_marks_paid():
    i = inv()
    s = svc(i)
    s.record_cash(CashPaymentCreate(invoice_id=i.invoice_id, amount_paid=D("1000")), CTX)
    assert i.status == "paid"
    assert s.repo.created[0]["payment_method"] == "cash"


def test_partial_payment():
    i = inv()
    s = svc(i)
    s.record_cash(CashPaymentCreate(invoice_id=i.invoice_id, amount_paid=D("400")), CTX)
    assert i.status == "partially_paid"


def test_second_payment_completes():
    i = inv("partially_paid")
    s = svc(i, paid=D("400"))
    s.record_cash(CashPaymentCreate(invoice_id=i.invoice_id, amount_paid=D("600")), CTX)
    assert i.status == "paid"


def test_overpayment_becomes_credit():
    i = inv()
    s = svc(i)
    s.record_cash(CashPaymentCreate(invoice_id=i.invoice_id, amount_paid=D("1200")), CTX)
    values, allocated = s.repo.created
    assert allocated == D("1000") and values["overpayment_credit"] == D("200")


@pytest.mark.parametrize("status", ["void", "paid"])
def test_cannot_pay_void_or_paid(status):
    i = inv(status)
    with pytest.raises(ConflictError):
        svc(i).record_cash(CashPaymentCreate(invoice_id=i.invoice_id, amount_paid=D("10")), CTX)


def test_zero_amount_rejected():
    with pytest.raises(Exception):
        CashPaymentCreate(invoice_id=uuid.uuid4(), amount_paid=D("0"))


def test_chain_hash_depends_on_previous():
    a = chain_hash(None, "R1", "i", D("5"), "t")
    b = chain_hash(a, "R2", "i", D("5"), "t")
    assert a != b and len(a) == 64
    assert chain_hash(None, "R1", "i", D("5"), "t") == a
