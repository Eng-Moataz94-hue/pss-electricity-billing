# عقود الكتابة في API (اليوم 2 - المرحلة C)
المساعد: PSS development agent. التاريخ: 2026-12-06 00:08
كل قاعدة هنا لها مصدر: ملف وسطر، أو استجابة فعلية مُشغّلة.

## شكل الأخطاء الموحد (مصدر: app/exceptions/api.py وapp/main.py)
- 422 validation_error: `{"code":"validation_error","message":"بيانات الطلب غير صحيحة","details":[{"field":"station_code","message":"Field required"}]}`
  مثال حقيقي (TestClient، POST /api/v1/stations/ بلا station_code): `2026-12-06 00:08` أعاد الحقل details بدلالة الحقل. ملاحظة: details أُضيف اليوم إضافةً (code وmessage لم يتغيرا، و79 اختبارًا ما زالت ناجحة).
- 403 forbidden: `{"code":"forbidden","message":"لا تملك صلاحية تنفيذ هذا الإجراء"}` — مثال حقيقي: POST /api/v1/stations/ بلا صلاحية.
- 409 conflict: `{"code":"conflict","message":"العملية تتعارض مع حالة السجل"}` — المصدر: app/repositories/common.py (commit_or_conflict يحوّل IntegrityError إلى 409). رسالة عامة؛ الواجهة تعرض "الكود مستخدم من قبل" عند 409 على إنشاء يحمل كودًا.
- 401 unauthorized / 404 not_found / 503 dependency_unavailable: نفس النمط code+message.

## stations (المصدر: app/api/v1/stations.py، app/schemas/station.py، app/services/station_service.py)
- إنشاء: POST /api/v1/stations/ — صلاحية network.manage + **is_super_admin إلزامي** (station_service.create سطر ~33: غير المدير الأعلى يرفض بـ403).
  الحقول: station_code (إلزامي، 1-20)، station_name (إلزامي، 1-120)، city (اختياري، حتى 60)، complaints_phone (اختياري، حتى 20)، grace_period_days (اختياري، ≥0). access_status لا يُقبل عند الإنشاء؛ الافتراضي active.
- تعديل: PATCH /api/v1/stations/{id} — network.manage + نطاق المحطة. station_code قابل للتعديل عند الخادم (لا حكم يمنعه)، لكن الواجهة ستجعله غير قابل للتعديل بعد الإنشاء (قرار واجهة).
- تغيير الحالة: PATCH /api/v1/stations/{id}/status — network.manage + نطاق المحطة. الجسم: access_status ∈ (active, suspended) (قائمة مغلقة، station.py سطر 7)، suspended_reason عند الإيقاف. من يملك network.manage ضمن نطاق المحطة يستطيع؛ المدير الأعلى يتجاوز النطاق.
- لا حذف مادي إطلاقًا (لا DELETE في الراوتر).

## areas (المصدر: app/api/v1/areas.py، app/schemas/area.py)
- إنشاء: POST /api/v1/areas/ — network.manage. الحقول: station_id (إلزامي)، area_code (إلزامي، 1-30)، area_name (إلزامي، 1-100)، parent_area_id (اختياري؛ يجب أن يكون من نفس المحطة — تحقق الخادم في area_service).
- تعديل: PATCH /api/v1/areas/{id} — network.manage. يشمل is_active (تعطيل/تفعيل). لا حذف.

## distribution_boxes (المصدر: app/api/v1/distribution_boxes.py، app/schemas/distribution_box.py، information_schema)
- إنشاء: POST /api/v1/distribution-boxes/ — network.manage. الحقول: station_id (إلزامي)، area_id (اختياري؛ إن وُجد يجب أن يتبع نفس المحطة)، box_code (إلزامي، 1-50)، area_name (إلزامي، 1-100)، neighborhood (إلزامي، 1-100)، street_address (إلزامي)، cable_type (إلزامي، 1-20)، gateway_mac (اختياري، حتى 17، عليه UNIQUE فعلي في القاعدة: distribution_boxes_gateway_mac_key)، gps_lat/gps_lng (اختياريان).
- تعديل: PATCH /api/v1/distribution-boxes/{id} — network.manage.
- **لا حذف ولا تعطيل: الجدول الحي بلا عمود is_active/status (تحقق information_schema بتاريخ اليوم 2-A). التراجع الوحيد عن صندوق = حذف SQL بموافقة منفصلة.**

## tariffs + slabs (المصدر: app/api/v1/tariffs.py، app/schemas/tariff.py، app/services/tariff_service.py)
- إنشاء تعرفة: POST /api/v1/tariffs/ — tariffs.manage. الحقول: tariff_code (إلزامي، 1-50)، tariff_name (إلزامي، 1-150)، pricing_type (إلزامي، نص حر حتى 20 — لا قائمة مغلقة؛ القيمة المعتمدة اليوم "tiered")، fixed_fee_1phase (إلزامي، ≥0)، fixed_fee_3phase (إلزامي، ≥0)، other_fixed_fees وmax_expected_increase_pct وeffective_from/effective_to وis_active (اختيارية). station_id اختياري: فارغ = تعرفة عامة، معبّأ = مرتبطة بمحطة (المعتمد اليوم: مرتبطة بمحطة إب).
- تعديل تعرفة: PATCH /api/v1/tariffs/{id} — tariffs.manage.
- شرائح: GET/POST /api/v1/tariffs/{id}/slabs وPATCH/DELETE /api/v1/tariffs/slabs/{slab_id} — tariffs.manage. حذف الشريحة هو DELETE الوحيد في الـAPI كله.
- تحقق الشرائح عند الخادم (tariff_service._validate_slab_range): منع تكرار slab_order ومنع تداخل النطاقات، والمخالفة 409. النطاق من from_kwh شامل إلى to_kwh غير شامل؛ الأخيرة to_kwh=NULL.

## القواعد التي تعكسها الواجهة (C2)
| العملية | الصلاحية | شرط إضافي |
|---|---|---|
| إنشاء محطة | network.manage | is_super_admin |
| تعديل/تعليق محطة | network.manage | نطاق المحطة |
| إنشاء/تعديل منطقة أو صندوق | network.manage | نطاق المحطة |
| إنشاء/تعديل تعرفة وشرائح | tariffs.manage | نطاق المحطة إن كانت مرتبطة |
| حذف شريحة | tariffs.manage | بتأكيد في الواجهة |
إخفاء الأزرار يعتمد على قائمة permissions من /auth/me فقط، لا اسم الدور.
