# الخطوة 5: الوحدات الأساسية (المحطات، المناطق، الصناديق، التعرفة، المشتركون، الاشتراكات، العدادات)

## البداية
- التاريخ: 2026-12-05
- آخر تحديث: 2026-12-05 22:49:32

## الهدف
تصحيح وحدة `stations` لتطابق الأعمدة الحية، ثم بناء بقية وحدات المرحلة 5 بنفس النمط (نموذج SQLAlchemy مطابق للبنية الحية + مخططات Pydantic + مستودع + خدمة + راوتر + اختبارات)، دون أي اتصال بالقاعدة الحية.

## ما نُفذ

### 5-أ: تصحيح stations + المناطق + صناديق التوزيع
- `models/station.py` جديد بالأعمدة الحية: `station_code`, `station_name`, `city`, `complaints_phone`, `grace_period_days`, `access_status`, `suspended_reason`, `suspended_at`, `suspended_by_user_id`, `created_at` (حُذف `code/name/area_id` الخاطئة).
- `models/area.py` و`models/distribution_box.py` مطابقة للبنية الحية (بما فيها `area_name` و`neighborhood` و`street_address` و`cable_type` و`gateway_mac` الفريد و`feeder_meter_id`، وبلا `box_name`).
- تصحيح فروق `users`: `status` أصبح يقبل NULL، و`failed_login_attempts` أصبح `SmallInteger`.
- خدمات تفرض الصلاحية ونطاق المحطات (`user_stations`) في كل عملية؛ إنشاء المحطة لمدير النظام فقط.
- مسارات: `GET/POST /api/v1/stations/`، `GET/PATCH /api/v1/stations/{id}`، `PATCH /api/v1/stations/{id}/status` (تعليق/تفعيل مع سبب ووقت ومنفّذ)، ونفس النمط لـ `/api/v1/areas/` و`/api/v1/distribution-boxes/`.
- تحققات: المنطقة الأم يجب أن تكون في نفس المحطة مع منع الدورات (cycles)، ومنطقة الصندوق يجب أن تتبع محطته.

### 5-ب: التعرفة والشرائح والمشتركون والاشتراكات والعدادات
- `models/tariff.py` (Tariff + TariffSlab)، `models/subscriber.py`، `models/subscription.py`، `models/meter.py` — كلها مطابقة للبنية الحية (33 جدولًا/379 عمودًا كما في الـPDF والتحقق الحي).
- التعرفة: `station_id` اختياري؛ التعرفة العامة (بلا محطة) ينشئها ويعدّلها مدير النظام فقط وتظهر للجميع. الشرائح: منع التداخل ومنع تكرار `slab_order` ومنع `to_kwh <= from_kwh`، والشريحة المفتوحة (`to_kwh = NULL`) مدعومة، مع إمكان حذف الشرائح (بيانات هيكلية غير مالية).
- المشتركون: التحقق من وجود المحطة و`user_id` عند ربطه، والتكرار (الرمز/الجوال/الهوية) يُعاد 409.
- الاشتراكات: المشترك يجب أن يتبع نفس المحطة، والتعرفة إما عامة أو تابعة لنفس المحطة. تفعيل `is_away_mode` يضبط `away_since` تلقائيًا وإلغاؤه يصفّره.
- العدادات: الصندوق والاشتراك (إن وُجدا) يجب أن يتبعا نفس المحطة؛ عداد المغذي (feeder) لا يُربط باشتراك.
- مسارات جديدة: `/api/v1/tariffs/` (+`/slabs` متداخلة و`/slabs/{id}` معرّفة قبل `/{tariff_id}` لتفادي التقاط المسار)، `/api/v1/subscribers/`، `/api/v1/subscriptions/`، `/api/v1/meters/`.
- ملف seeds مقترح `database/seeds/phase5_permissions.sql` لرموز الصلاحيات الجديدة (غير مطبق).
- إصلاح بيئة: إضافة `email-validator` إلى `backend/requirements.txt` (كان الاستيراد يفشل بدونه).

## الملفات المتأثرة
- جديدة: نماذج/مخططات/مستودعات/خدمات/راوترات للوحدات السبع، `repositories/common.py` (تحويل خرق القيود إلى 409)، `tests/test_phase5_network.py`، `tests/test_phase5_core.py`، `database/seeds/phase5_permissions.sql`.
- معدّلة: `models/user.py`، `api/v1/deps.py`، `main.py`، `requirements.txt`، `schemas/station.py`، `repositories/station_repository.py`، `services/station_service.py`، `api/v1/stations.py`.

## الاختبارات
- `python -m compileall -q app` نجح.
- توليد OpenAPI: 30 مسارًا.
- `python -m pytest tests -q`: **50 ناجحًا** (8 مرحلة 4 + 42 جديدة): صلاحيات 403، نطاق المحطات سماح/رفض، إنشاء محطة لغير المدير مرفوض، تعليق/تفعيل المحطة، دورة المناطق مرفوضة، تداخل الشرائح وتكرار الترتيب ومناطق الاشتراك/التعرفة/الصندوق المخالفة للمحطة مرفوضة، منع ربط عداد المغذي باشتراك، وضع away يضبط الوقت ويصفّره.
- الاختبارات تعمل دون قاعدة بيانات (مستودعات وهمية وحقن تبعيات)؛ التحقق على القاعدة الحية مؤجل ومسجل في `04_OPEN_ISSUES.md`.

## المشاكل والملاحظات
- لا حذف مادي للمحطات/المناطق/الصناديق/المشتركين/الاشتراكات/العدادات (لا أعمدة soft delete في البنية الحية؛ التعليق عبر `access_status`/`is_active`)؛ حذف الشرائح فقط مسموح لأنها بيانات هيكلية غير مالية.
- قيم `access_status` المقبولة حاليًا `active`/`suspended` (افتراض موثق حتى تظهر قيم فعلية).
- رموز الصلاحيات الجديدة بيانات seeds مقترحة تحتاج تطبيقًا بموافقة المستخدم.
