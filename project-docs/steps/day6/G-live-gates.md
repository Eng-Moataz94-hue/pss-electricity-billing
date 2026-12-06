# 6-G البوابتان الحيتان G6c وG6a (معتمدتان)
الوكيل: PSS development | 2026-12-06 18:32
اعتماد المستخدم: "نعم موافق" (18:10) شمل G6c وG6a. G6b (محطة ثانية) وGx (GitHub) غير معتمدين ولم يُنفذا.

## G6c فهرس meter_readings (نُفذ، بلا أثر قابل للقياس الآن)
- DDL المعتمدة حرفيًا: CREATE INDEX IF NOT EXISTS idx_meter_readings_meter_recorded ON meter_readings (meter_id, recorded_at DESC) — نجحت، والفهرس ظاهر في pg_indexes.
- EXPLAIN قبل: Seq Scan بتكلفة 11.63 وتنفيذ 0.110ms. بعد: ما زال Seq Scan (الجدول 29 صفًا فقط والمخطط لا يختار فهرسًا لهذا الحجم) بتكلفة 1.37 وتنفيذ 0.088ms.
- زمن API (وسيط 15 محاولة): قبل 1,276ms وبعد 1,603ms — لا تحسن؛ الزمن مقيد بالشبكة إلى Supabase. الفائدة مستقبلية عند نمو الجدول. أبلغنا المستخدم بذلك بصدق.

## G6a مستخدمان تجريبيان (يعملان)
- عبر POST /api/v1/users/ فقط: demo_employee (company_employee، e67cf652-0074-4fc9-b8cc-0afb8e0d8d2a) وdemo_technician (technician، 8b809f1d-aaf2-41b2-b40b-883ed0b29054)، كلاهما مربوط بمحطة IBB-01 فقط. كلمات المرور المولدة في .local-secrets/g6a-demo-users.txt (git-ignored). التراجع: تعطيل الحسابين (~6 صفوف).
- أدلة RBAC بأكواد HTTP:
  - company_employee: قراءات 200، وPOST /users/ ‏403 وPOST /tariffs/ ‏403. لوحته الحية تعمل (screens/g6a-employee-home.png).
  - technician: شريط جانبي 9 عناصر، GET /users/ ‏403 وGET /invoices/ ‏403 وGET /payments/ ‏403 وGET /reports/summary ‏403 مع لافتة "لا تملك صلاحية تنفيذ هذا الإجراء" (screens/g6a-technician-home.png)، وGET /readings/ و/stations/ ‏200.
- عزل المحطات: لا توجد محطة ثانية (G6b غير معتمدة)، فالعزل المتبادل موثق كتغطية اختبارات وحدة فقط — بصدق، لا كدليل حي.
- ملاحظة: دور company_employee يملك users.view (سرد المستخدمين عبر API) بلا عنصر واجهة مقابل — قرار صلاحيات سابق لم يُغير.
