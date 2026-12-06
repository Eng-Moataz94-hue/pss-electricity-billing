# اليوم 1 - المرحلة C: تشغيل الباكند على القاعدة الحية (قراءة فقط)
المساعد: PSS development agent. التاريخ: 2026-12-05 23:33

## الدليل
- uvicorn يعمل: /docs = 200، /api/v1/health = 200، /auth/me بلا توكن = 401، /stations بلا توكن = 401.
- CORS: OPTIONS على /auth/login من http://localhost:5173 يرجع 200 مع access-control-allow-origin لنفس الأصل.
- دور الاتصال: current_user = postgres، rolbypassrls = true، rolsuper = false. النتيجة: الباكند يتجاوز RLS، فسياسات RLS لن تقيّده؛ تفعيلها لن يكسر الباكند لكنه أيضًا لا يحميه (الحماية في الباكند نفسه). RLS مفيد فقط لمنع الوصول المباشر من anon/authenticated.
- كل مسارات GET الـ21 جُرّبت على القاعدة الحية (جلسة read only وتجاوز المصادقة في الاختبار، لا توكن حقيقي بعد): كلها 200، لا 5xx ولا 422 ولا 403.

## أخطاء وُجدت وأُصلحت (لم تكشفها اختبارات الـ mock)
1. GET /users كان يعطي 500: AttributeError: Query has no scalar_one. أُصلح باستخدام scalar().
2. /reports/summary كان يعيد meters=1 وsubscribers=1 على جداول فارغة (count بلا select_from). أُصلح.

## لم يثبت
- مسارات الكتابة (POST/PATCH) على القاعدة الحية.
- تسجيل دخول حقيقي وتوكن حقيقي (ينتظر المرحلة B).
