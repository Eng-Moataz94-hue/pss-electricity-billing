# تسليم الجلسة التالية (Handoff)

## البداية
- التاريخ: 2026-12-04
- آخر تحديث: 2026-12-05 21:46:22

## الحالة الحالية
- المرحلة 1 مكتملة. المرحلة 4 مكتملة برمجياً ومختبرة محلياً (8/8)؛ لا مستخدمين حقيقيين للتحقق الحي.
- ✅ تحقق حي جديد: Session pooler يعمل (`SELECT 1=1`، 33 جدولاً). البنية الحية = 33 جدولاً/379 عموداً/93 FK/151 قيداً، RLS على 33 جدولاً بـ0 policies، كل الجداول فارغة.
- ⚠️ لا يوجد `SUPABASE_JWT_SECRET`؛ `/auth/v1/health` → 200 فقط عند إرسال `apikey`.
- المرحلة 5 قيد التنفيذ: `stations` ما زال مبدئياً بالأسماء الخاطئة.
- MQTT Consumer والمحاكي stubs؛ `web-dashboard` و`mobile-app` و`docs` و`scripts` فارغة.
- لا يوجد commit في هذه الجلسة (حسب الطلب). القاعدة للقراءة فقط.

## أهم الفروق المكتشفة (الكود → القاعدة)
- `stations`: `(code, name, area_id:int)` خاطئ؛ الصحيح `station_code`, `station_name`, `city`, `complaints_phone`, `grace_period_days`, `access_status`, ... بلا `area_id`.
- `users.status`: يقبل NULL في القاعدة، لكن النموذج يفرض NOT NULL. `failed_login_attempts`: `smallint` في القاعدة، `Integer` في النموذج.
- `distribution_boxes`: يوجد `station_id` و`area_name` و`gateway_mac` UNIQUE؛ لا يوجد `box_name`.
- `user_stations` PK فعلي: `(user_id, station_id, granted_by_user_id)` — مطابق للنموذج.

## الأوامر المطلوبة للتشغيل والاختبار
- التثبيت: `python -m pip install -r backend/requirements.txt`
- الفحص: `python -m compileall -q backend/app`
- الاختبارات: `python -m pytest tests -q` من مجلد `backend/`
- التشغيل: `uvicorn app.main:app --app-dir backend --reload --port 8000`
- التحقق الحي: `python test_db.py` من الجذر (قد يحتاج مهلة 45 ثانية)
- التوثيق: `http://127.0.0.1:8000/docs`، الصحة: `GET /api/v1/health`

## العقبات
1. القاعدة فارغة: لا يوجد مستخدم اختبار للتحقق بالتوكن؛ **يحتاج تأكيد المستخدم** قبل إنشاء مستخدم أو تطبيق seeds.
2. RLS مفعّل بلا policies: **يحتاج قرار المستخدم** لتطبيق `database/schema/phase4_rls.sql` (قرار أمان)؛ لا يُطبَّق الآن.
3. `SUPABASE_JWT_SECRET` غائب؛ التحقق يعتمد على الشبكة (Fail Closed).
4. `flutter` غير مثبت في البيئة؛ لا يمكن بناء APK/اختبار Flutter فعلياً.
5. Rate Limiting وIdempotency مؤجلان للمرحلة 11.

## ما الخطوة التالية بالتفصيل
1. تشغيل الخادم واختبار `/api/v1/health` ومسارات auth/RBAC/المحطات فعلياً (بdependency overrides للاختبار), وتسجيل النتائج في `06_TEST_REPORT.md`.
2. تصحيح `schemas/station.py` و`repositories/station_repository.py` و`services/station_service.py` و`api/v1/stations.py` و`policies` لتطابق الأعمدة الحية، مع `require_permission` وتقييد النطاق عبر `user_stations` في الخادم.
3. المرحلة 5 بنفس النمط: areas → distribution_boxes → subscribers/subscriptions → meters → tariffs/tariff_slabs، مع اختبارات نجاح/فشل/صلاحيات.
4. تحديث `project-docs/` بعد كل خطوة؛ لا commit ولا push إلا بطلب المستخدم.
