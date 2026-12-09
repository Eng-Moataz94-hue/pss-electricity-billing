from decimal import Decimal

from sqlalchemy import and_, case, func, text
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.meter import Meter
from app.models.meter_reading import MeterReading
from app.models.ops import Alert, Complaint, TechnicalIssue
from app.models.subscriber import Subscriber
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids


class ReportService:
    def __init__(self, db: Session):
        self.db = db

    def _scope(self, query, model, station_id, scoped):
        if station_id is not None:
            return query.filter(model.station_id == station_id)
        if scoped is not None:
            return query.filter(model.station_id.in_(scoped or [None]))
        return query

    def summary(self, station_id, context: AuthContext) -> dict:
        if station_id is not None:
            ensure_station_access(context, station_id)
        scoped = scoped_station_ids(context)
        q = lambda model, *cols: self._scope(self.db.query(*cols).select_from(model), model, station_id, scoped)

        derived = derived_status_case()
        invoice_rows = q(Invoice, derived, func.count(), func.coalesce(func.sum(Invoice.total_amount), 0)).group_by(derived).all()
        return {
            "meters": q(Meter, func.count()).scalar(),
            "subscribers": q(Subscriber, func.count()).scalar(),
            "consumed_kwh": str(Decimal(q(MeterReading, func.coalesce(func.sum(MeterReading.consumed_kwh), 0)).scalar())),
            "invoices_by_status": {
                (status or "unknown"): {"count": count, "total": str(Decimal(total))}
                for status, count, total in invoice_rows
            },  # المتأخر مشتق عند القراءة: issued وتاريخ الاستحقاق ماضٍ تُعرض overdue (M4)
            "open_alerts": q(Alert, func.count()).filter((Alert.is_resolved.is_(None)) | (Alert.is_resolved.is_(False))).scalar(),
            "open_complaints": q(Complaint, func.count()).filter(Complaint.status.in_(["open", "in_progress"])).scalar(),
            "open_issues": q(TechnicalIssue, func.count()).filter(TechnicalIssue.status.in_(["open", "in_progress"])).scalar(),
        }


def derived_status_case():
    """تعبير SQL لحالة الفاتورة المشتقة في قواميس التقارير (M4).

    المتأخر = فاتورة issued و due_date < CURRENT_DATE → تُعرض overdue.
    يُشتق عند القراءة فقط: لا UPDATE ولا تغيير مخزّن في القاعدة.
    """
    return case(
        (and_(Invoice.status == "issued", Invoice.due_date < func.current_date()), "overdue"),
        else_=func.coalesce(Invoice.status, "unknown"),
    )


def decimal_str(value) -> str:
    """المبالغ Decimal نصًا دائمًا في استجابات التقارير."""
    return str(Decimal(str(value if value is not None else 0)))


def collection_rate(due_total, collected_total) -> str | None:
    """G5: نسبة التحصيل % بنص عشري (Decimal) — لا float. None حين لا مستحق (لا قسمة على صفر)."""
    due = Decimal(str(due_total or 0))
    collected = Decimal(str(collected_total or 0))
    if due <= 0:
        return None
    rate = (collected / due * Decimal("100")).quantize(Decimal("0.01"))
    return str(rate)


def alert_summary(rows) -> dict:
    """G5: ملخص التنبيهات حسب النوع والحالة من صفوف (النوع، محلول، العدد).

    الحالة النصية المتوقعة في الواجهة: open / resolved.
    """
    by_type: dict[str, dict[str, int]] = {}
    totals = {"open": 0, "resolved": 0}
    for alert_type, resolved, count in rows:
        kind = str(alert_type or "unknown")
        key = "resolved" if resolved else "open"
        bucket = by_type.setdefault(kind, {"open": 0, "resolved": 0})
        bucket[key] += int(count)
        totals[key] += int(count)
    return {"by_type": by_type, "totals": totals}


def revenue_summary(due_total, collected_total) -> dict:
    due = Decimal(str(due_total or 0))
    collected = Decimal(str(collected_total or 0))
    return {"due": str(due), "collected": str(collected), "outstanding": str(max(due - collected, Decimal("0")))}


class DetailedReports:
    """تقارير 6-A: أرقام من القاعدة مباشرة بتجميع SQL. التصفية بالمحطة (ضمن نطاق المستخدم) والفترة."""

    def __init__(self, db: Session):
        self.db = db

    def _scope_sql(self, station_id, scoped, alias):
        if station_id is not None:
            return f" AND {alias}.station_id = :station_id", {"station_id": station_id}
        if scoped is not None:
            return f" AND {alias}.station_id = ANY(:scoped)", {"scoped": list(scoped)}
        return "", {}

    def build(self, station_id, period_id, context: AuthContext) -> dict:
        if station_id is not None:
            ensure_station_access(context, station_id)
        scoped = scoped_station_ids(context)
        run = lambda sql, params: self.db.execute(text(sql), params).all()

        sc_r, p_r = self._scope_sql(station_id, scoped, "r")
        sc_i, p_i = self._scope_sql(station_id, scoped, "i")
        sc_c, p_c = self._scope_sql(station_id, scoped, "c")
        sc_t, p_t = self._scope_sql(station_id, scoped, "t")
        per_r = " AND r.period_id = :period_id" if period_id else ""
        per_i = " AND i.period_id = :period_id" if period_id else ""
        per = {"period_id": period_id} if period_id else {}

        daily = run("SELECT (timezone('Asia/Aden', r.recorded_at))::date AS d, COALESCE(SUM(r.consumed_kwh), 0) FROM meter_readings r "
                    "WHERE r.recorded_at IS NOT NULL" + sc_r + per_r + " GROUP BY 1 ORDER BY 1", {**p_r, **per})
        by_period = run("SELECT bp.period_code, COALESCE(SUM(r.consumed_kwh), 0) FROM meter_readings r "
                        "JOIN billing_periods bp ON bp.period_id = r.period_id WHERE TRUE" + sc_r + per_r +
                        " GROUP BY bp.period_code, bp.start_date ORDER BY bp.start_date", {**p_r, **per})
        due = run("SELECT COALESCE(SUM(i.total_amount), 0) FROM invoices i WHERE i.status <> 'void'" + sc_i + per_i, {**p_i, **per})[0][0]
        collected = run("SELECT COALESCE(SUM(pa.allocated_amount), 0) FROM payment_allocations pa JOIN invoices i ON i.invoice_id = pa.invoice_id "
                        "WHERE i.status <> 'void'" + sc_i + per_i, {**p_i, **per})[0][0]
        # المتأخر (M4): اشتقاق عند القراءة — issued (أو overdue مخزّنة) وتاريخ الاستحقاق ماضٍ.
        overdue = run("SELECT i.invoice_number, i.total_amount - COALESCE((SELECT SUM(pa.allocated_amount) FROM payment_allocations pa "
                      "WHERE pa.invoice_id = i.invoice_id), 0) AS rem, i.due_date FROM invoices i "
                      "WHERE i.status IN ('issued','overdue') AND i.due_date < CURRENT_DATE" + sc_i + per_i + " ORDER BY i.due_date", {**p_i, **per})
        # G5: الاستهلاك حسب صندوق التوزيع (العداد غير المربوط بصندوق يُعرض «بلا صندوق»).
        sc_r5, p_r5 = self._scope_sql(station_id, scoped, "r")
        by_box = run("SELECT COALESCE(db.box_code, '—'), COALESCE(db.neighborhood, ''), COALESCE(SUM(r.consumed_kwh), 0) "
                     "FROM meter_readings r JOIN meters m ON m.meter_id = r.meter_id "
                     "LEFT JOIN distribution_boxes db ON db.box_id = m.box_id WHERE TRUE" + sc_r5 + per_r +
                     " GROUP BY db.box_code, db.neighborhood ORDER BY 3 DESC", {**p_r5, **per})
        # G5: ملخص التنبيهات حسب النوع والحالة (قراءة فقط، بلا تغيير أي إنذار).
        sc_a, p_a = self._scope_sql(station_id, scoped, "a")
        alert_rows = run("SELECT COALESCE(a.alert_type,'unknown'), COALESCE(a.is_resolved, FALSE), COUNT(*) "
                         "FROM alerts a WHERE TRUE" + sc_a + " GROUP BY 1, 2", p_a)
        complaints = run("SELECT COALESCE(c.status,'unknown'), COUNT(*) FROM complaints c WHERE TRUE" + sc_c + " GROUP BY 1", p_c)
        issues = run("SELECT COALESCE(t.status,'unknown'), COUNT(*) FROM technical_issues t WHERE TRUE" + sc_t + " GROUP BY 1", p_t)
        top = run("SELECT sb.subscriber_code, sb.full_name, COALESCE(SUM(r.consumed_kwh), 0) AS kwh FROM meter_readings r "
                  "JOIN meters m ON m.meter_id = r.meter_id JOIN subscriptions s ON s.subscription_id = m.subscription_id "
                  "JOIN subscribers sb ON sb.subscriber_id = s.subscriber_id WHERE TRUE" + sc_r + per_r +
                  " GROUP BY sb.subscriber_code, sb.full_name ORDER BY kwh DESC LIMIT 5", {**p_r, **per})
        revenue = revenue_summary(due, collected)
        return {
            "consumption_by_day": [{"day": str(d), "kwh": decimal_str(k)} for d, k in daily],
            # G5: نسبة التحصيل % = المحصّل ÷ المستحق (نص عشري، لا float؛ None إن كان المستحق صفرًا).
            "collection_rate": collection_rate(revenue["due"], revenue["collected"]),
            "consumption_by_box": [
                {"box_code": code, "neighborhood": hood or None, "kwh": decimal_str(kwh)}
                for code, hood, kwh in by_box
            ],
            "alerts_summary": alert_summary(alert_rows),
            "consumption_by_period": [{"period": c, "kwh": decimal_str(k)} for c, k in by_period],
            "revenue": revenue,
            "overdue_invoices": [{"invoice_number": n, "remaining": decimal_str(rem), "due_date": str(dd)} for n, rem, dd in overdue],
            "complaints_by_status": {k: n for k, n in complaints},
            "issues_by_status": {k: n for k, n in issues},
            "top_consumers": [{"subscriber_code": c, "full_name": n, "kwh": decimal_str(k)} for c, n, k in top],
        }
