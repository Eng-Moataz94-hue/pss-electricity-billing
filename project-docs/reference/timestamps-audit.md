---
id: timestamps-audit
type: reference
---
# جرد الأعمدة الزمنية القابلة لـNULL (اليوم 7، A1)
الوكيل: PSS development | 2026-12-06 21:23 | الطريقة: information_schema + SELECT عدّ على القاعدة الحية + قراءة مسارات الكتابة في الكود.

## السبب الجذري (مؤكد)
النماذج في backend/app/models تعلن `server_default=text("now()")` لأعمدة created_at، لكن **القاعدة الحية أُنشئت بلا أي DEFAULT خادمي** (information_schema: column_default فارغ لكل الأعمدة الـ31). SQLAlchemy يحذف العمود من INSERT اعتمادًا على الافتراضي الخادمي غير الموجود، فيُخزَّن NULL. والمساران الخامان (alert_rules.py) لا يمران على النماذج أصلًا.

## الجدول: العمود | هل الكود يملؤه فعليًا | NULL/الصفوف الآن
| العمود | مسار الكتابة | يُملأ؟ | NULL الآن |
|---|---|---|---|
| alerts.created_at | INSERT خام alert_rules.py:117 | لا | 5/5 |
| alerts.resolved_at | عند الحل (API) | نعم عند الحل فقط | 4/5 (الأربعة غير محلولة — متوقع) |
| notifications.sent_at | INSERT خام alert_rules.py:155 | لا | 5/5 |
| meter_readings.recorded_at | consumer/writers.py + API | نعم | 0/29 |
| meters.last_seen_at | consumer | نعم | 0/4 |
| meters.installed_at | meter_repository.create | لا | 4/4 |
| invoices.issue_date | billing service | نعم | 0/4 |
| payments.paid_at | payment service | نعم | 0/4 |
| stations.created_at | station_repository.create (ORM بلا افتراضي حي) | لا | 1/1 |
| subscribers.created_at | subscriber_repository.create | لا | 3/3 |
| subscriptions.created_at | subscription_repository.create | لا | 3/3 |
| users.created_at | rbac_repository.add_user + سكربت day1 خام | لا | 3/3 |
| user_stations.granted_at | rbac_repository.replace_user_stations | لا | 2/2 |
| complaints.created_at | ops_repository (ORM) | لا (سيكون NULL عند أول إنشاء) | 0/0 (فارغ) |
| technical_issues.created_at | ops_repository | لا (مستقبلًا) | 0/0 |
| maintenance_records.executed_at | ops_repository | لا (مستقبلًا) | 0/0 |
| ticket_status_history.changed_at | ops_repository | لا (مستقبلًا) | 0/0 |
| otp_codes / settings / gl_journal_postings / receipt_books / meter_commands / meter_reading_batches | خارج النطاق الحالي أو جداول فارغة | — | 0 صفوف |

## التصميم المعتمد للإصلاح (بلا DDL)
ضبط الوقت في الكود `datetime.now(timezone.utc)` عند الإنشاء في كل مسار كتابة أعلاه. لا DDL إلا إن رأى المستخدم غير ذلك.
