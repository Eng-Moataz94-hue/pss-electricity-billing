# Day 7 — تنفيذ G7a: إصلاح الطوابع الزمنية (مكتمل)

التاريخ: 2026-12-06 ~23:42 عدن. الموافقة: المستخدم (قرار 1: تعبئة إنذارات الصمت من last_seen؛ قرار 2: تاريخ هجرة 2026-11-10).

## أ) تعديلات الكود
1. `alert_rules.py`: الإنذارات تملأ `created_at` والإشعارات `sent_at` (نُفذ ضمن P1-5).
2. المستودعات تملأ عند الإنشاء: `station_repository`/`subscriber_repository`/`subscription_repository` (created_at)، `meter_repository` (installed_at)، `rbac_repository` (users.created_at في add_user، user_stations.granted_at في replace_user_stations).
3. `ops_repository`: create يملأ created_at/executed_at حيثما وُجدا، add_history يملأ changed_at (نماذج ops كانت تعتمد server_default غير موجود حيًا).
4. واجهة: fallback «-» موجود أصلًا في كل منسّقات التواريخ (fmtAden/fmtDateAden/fmtDateTimeAden/fmtRiyal) — لا تعديل لازم.

## ب) UPDATE الرجعي على القاعدة الحية (قبل/بعد موثق)
| الجدول | القاعدة | قبل NULL | بعد NULL |
|---|---|---|---|
| alerts (الانحداري) | created_at = recorded_at القراءة المرتبطة | 5 | 0 |
| alerts (الصمت ×4) | created_at = meters.last_seen_at (تقريبية ±2د) | — | 0 |
| notifications (alert) | sent_at = created_at التنبيه المرتبط | 4 مرتبطة | 0 |
| meters ×4 | installed_at = أول قراءة للعداد | 4 | 0 |
| users/subscribers/subscriptions/stations | created_at = 2026-11-10 (تاريخ هجرة موثق) | 3/3/3/1 | 0 |
| user_stations | granted_at = 2026-11-10 | 2 | 0 |
- الإشعارات المرجعية كلها مربوطة بتنبيهاتها (reference_id: صفر فارغ لـreference_type=alert).

## ج) اختبارات وحدة جديدة
- `backend/tests/test_phase9_timestamps.py` (6 اختبارات): تعبئة المستودعات + تعبئة alert_rules. أصلحت اختبار اشتراك (عمود account_number). الباكند الآن **96/96** (كان 90).

## هـ) التحقق
- SELECT قبل/بعد أعلاه؛ إنشاء محطة عبر API أثبت created_at حيًا: TEST-G7A (`4c9dadf9-5b8e-4e6c-a18d-db5d0e079f0d`) created_at=2026-12-06T20:42:51Z ثم علّقت (suspended، لا حذف).
- الأطقم: باكند 96/96، مستهلك 22/22، واجهة 41/41.
- A1.5 (تنبيه MQTT حي) اعتُمد لاحقًا ويُنفذ بعد تسلسل G7b.
