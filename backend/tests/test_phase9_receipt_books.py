"""G7b-3: ترقيم الإيصالات من دفاتر المحصلين."""
import uuid
from decimal import Decimal as D
from types import SimpleNamespace

import pytest

from app.exceptions.api import ConflictError
from app.services.payment_provider import CashProvider
from app.services.payment_service import PaymentService
from tests.test_phase5_core import make_context
from tests.test_phase7_payments import FakeInvoices, FakePayments, inv


class FakeBooks:
    def __init__(self, book=None):
        self.book = book

    def get_active_locked(self, station_id, user_id):
        return self.book


def svc(inv_obj, paid=D("0"), book=None):
    s = PaymentService.__new__(PaymentService)
    s.repo, s.invoices, s.provider = FakePayments(paid), FakeInvoices(inv_obj), CashProvider()
    s.books = FakeBooks(book)
    return s


def ctx():
    return make_context(is_super_admin=True)


def pay(amount, receipt=None):
    return SimpleNamespace(invoice_id=None, amount_paid=D(amount), receipt_number=receipt,
                           sender_name="اختبار")


def book(series="A", from_no=1, to_no=3, last=0):
    return SimpleNamespace(series_code=series, from_no=from_no, to_no=to_no,
                           last_used_no=last, status="active")


def test_sequential_receipt_from_book():
    i = inv(status="issued", total="1000")
    b = book()
    p = pay("500")
    p.invoice_id = i.invoice_id
    out = svc(i, book=b).record_cash(p, ctx())
    assert out.receipt_number == "A-1"
    assert b.last_used_no == 1


def test_second_payment_increments():
    i = inv(status="issued", total="1000")
    b = book(last=1)
    p = pay("500")
    p.invoice_id = i.invoice_id
    out = svc(i, book=b).record_cash(p, ctx())
    assert out.receipt_number == "A-2"


def test_exhausted_book_rejected():
    i = inv(status="issued", total="1000")
    b = book(to_no=3, last=3)
    p = pay("500")
    p.invoice_id = i.invoice_id
    with pytest.raises(ConflictError):
        svc(i, book=b).record_cash(p, ctx())


def test_manual_receipt_kept_even_with_book():
    i = inv(status="issued", total="1000")
    b = book()
    p = pay("500", receipt="MANUAL-9")
    p.invoice_id = i.invoice_id
    out = svc(i, book=b).record_cash(p, ctx())
    assert out.receipt_number == "MANUAL-9"
    assert b.last_used_no == 0


def test_no_book_falls_back_to_rc_format():
    i = inv(status="issued", total="1000")
    p = pay("500")
    p.invoice_id = i.invoice_id
    out = svc(i, book=None).record_cash(p, ctx())
    assert out.receipt_number.startswith("RC-")
