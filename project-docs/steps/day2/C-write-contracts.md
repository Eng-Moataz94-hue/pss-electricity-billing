# اليوم 2 - المرحلة C: عقود الكتابة في API
المساعد: PSS development agent. التاريخ: 2026-12-06 00:09

- الملف: reference/api-write-contracts.md.
- مصدر كل قاعدة موثق فيه (ملف وسطر أو استجابة فعلية عبر TestClient).
- أمثلة أخطاء حقيقية مُشغّلة: 422 (بلا station_code)، 403 (بلا صلاحية)، 409 (مصدرها commit_or_conflict في app/repositories/common.py).
- تغيير كود مسموح: 422 صار يعيد details بأسماء الحقول (إضافة فقط؛ code وmessage كما هما، و79 اختبار باكند ناجح بعدها). ضروري لإظهار الخطأ تحت الحقل في D3.
- نتيجة C2: جدول الصلاحيات لكل عملية، ومن يغيّر access_status (network.manage ضمن النطاق أو المدير الأعلى).
