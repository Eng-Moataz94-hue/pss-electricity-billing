# واجهات البرمجة (API)

## البداية
- التاريخ: 2026-12-04
- الوقت: 23:51:48
- آخر تحديث: 2026-12-05 02:31:59

## الأساسيات
- البادئة `/api/v1/`. توثيق تلقائي: `/docs` و`/openapi.json`.
- المصادقة: ترويسة `Authorization: Bearer < Supabase access token >` لكل المسارات عدا `/login` و`/refresh` و`/health`.
- استجابات الأخطاء الموحدة: `{"code": "...", "message": "..."}` مع 400/401/403/404/409/422/503.
- لا تُعرض تفاصيل الاستثناءات التقنية أو قيم `.env`.

## المسارات المنفذة في المرحلة 4
| الطريقة | المسار | الصلاحية | الوصف |
|---|---|---|---|
| GET | `/api/v1/health` | عام | فحص الحالة |
| POST | `/api/v1/auth/login` | عام | تسجيل الدخول عبر Supabase Auth (email + password) |
| POST | `/api/v1/auth/refresh` | عام | تجديد الرمز |
| POST | `/api/v1/auth/logout` | مصادقة | إنهاء الجلسة في Supabase Auth |
| GET | `/api/v1/auth/me` | مصادقة | الهوية + الأدوار + الصلاحيات + نطاق المحطات |
| GET | `/api/v1/users/` | `users.view` | قائمة المستخدمين (بحث/ترقيم/نطاق محطات) |
| POST | `/api/v1/users/` | `users.create` | إنشاء مستخدم (Supabase Auth +Profile محلي) |
| GET | `/api/v1/users/{id}` | `users.view` | تفاصيل مستخدم |
| PATCH | `/api/v1/users/{id}` | `users.update` | تعديل الاسم/النوع/الحالة |
| PATCH | `/api/v1/users/{id}/status` | `users.update` | تفعيل/تعطيل/تجميد |
| PUT | `/api/v1/users/{id}/roles` | `users.update` | استبدال أدوار المستخدم |
| PUT | `/api/v1/users/{id}/stations` | `users.update` | استبدال نطاق المحطات |
| GET | `/api/v1/rbac/roles` | `settings.manage` | الأدوار مع صلاحياتها |
| GET | `/api/v1/rbac/permissions` | `settings.manage` | قائمة الصلاحيات |
| PUT | `/api/v1/rbac/roles/{id}/permissions` | `settings.manage` | استبدال صلاحيات الدور |

## ملاحظات تنفيذية
- `GET /api/v1/stations/` ما زال راوترًا مبدئيًا (المرحلة 5).
- كلمات المرور تُرسل إلى Supabase Auth ولا تُخزَّن محليًا؛ عمود `users.password_hash` يحمل تجزئة قيمة عشوائية غير مستخدمة للمصادقة (راجع `03_DECISIONS.md`).
- `users.create` يتطلب توفر Supabase Admin API؛ عند غياب الاتصال يُعاد 503 دون إنشاء سجل محلي.
- Rate Limiting وIdempotency Keys لم يُنفذا بعد (المرحلة 11).


## تحديث 2026-12-05 19:44 UTC
- `GET /api/v1/stations/`: يتطلب `stations.view` أو مديراً أعلى، يعيد أعمدة المحطة ضمن نطاق المستخدم مع `skip` و`limit` (1–100). لم يعد عاماً أو قائمة ثابتة؛ مختبر محلياً فقط.
- لم تنفذ عمليات كتابة المحطات. صلاحية القراءة مقترحة في ملف seeds ولم تُمنح أو تطبق؛ لا دليل على صلاحية كل مسارات المرحلة 4 للإنتاج.


## 2026-12-05 19:53 UTC
- `PUT /api/v1/users/{id}/stations`: غير المدير الأعلى يستبدل إسنادات المحطات الواقعة ضمن نطاقه فقط؛ الإسنادات الخارجية تبقى كما هي. لا تدل الاختبارات المحلية على الجاهزية الإنتاجية لعمليات المستخدمين الأخرى.


## 2026-12-05 19:54 UTC — المحطات
- `GET /api/v1/stations/{station_id}`: `stations.view` مع فحص النطاق.
- `POST /api/v1/stations/`: `stations.create` ومدير أعلى فقط؛ يتطلب `station_code`, `station_name`, `access_status`، ويدعم city وcomplaints_phone وgrace_period_days؛ 201 أو 409 عند تعارض القيد.
- `PATCH /api/v1/stations/{station_id}`: `stations.update` والنطاق؛ يغير البيانات الأساسية فقط. لا يقبل تغيير حالة الوصول أو بيانات الإيقاف. رموز الكتابة مقترحة وغير مطبقة.
