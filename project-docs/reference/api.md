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

## مسارات المرحلة 5 (2026-12-05)
| الطريقة | المسار | الصلاحية | الوصف |
|---|---|---|---|
| GET | `/api/v1/stations/` | `network.view` | قائمة المحطات (بحث/ترقيم/نطاق) |
| POST | `/api/v1/stations/` | `network.manage` + مدير نظام | إنشاء محطة |
| GET/PATCH | `/api/v1/stations/{id}` | `network.view`/`network.manage` | تفاصيل/تعديل |
| PATCH | `/api/v1/stations/{id}/status` | `network.manage` | تعليق/تفعيل مع سبب ووقت ومنفّذ |
| GET/POST | `/api/v1/areas/` | `network.view`/`network.manage` | قائمة/إنشاء منطقة (فلتر station_id) |
| GET/PATCH | `/api/v1/areas/{id}` | `network.view`/`network.manage` | تفاصيل/تعديل (is_active، منع دورات الأب) |
| GET/POST | `/api/v1/distribution-boxes/` | `network.view`/`network.manage` | قائمة/إنشاء صندوق (فلاتر station_id/area_id) |
| GET/PATCH | `/api/v1/distribution-boxes/{id}` | `network.view`/`network.manage` | تفاصيل/تعديل |
| GET/POST | `/api/v1/tariffs/` | `tariffs.view`/`tariffs.manage` | قائمة/إنشاء تعرفة (العامة للمدير فقط) |
| GET/PATCH | `/api/v1/tariffs/{id}` | `tariffs.view`/`tariffs.manage` | تفاصيل/تعديل |
| GET/POST | `/api/v1/tariffs/{id}/slabs` | `tariffs.view`/`tariffs.manage` | شرائح التعرفة |
| PATCH/DELETE | `/api/v1/tariffs/slabs/{id}` | `tariffs.manage` | تعديل/حذف شريحة |
| GET/POST | `/api/v1/subscribers/` | `subscribers.view`/`subscribers.create` | قائمة/إنشاء مشترك |
| GET/PATCH | `/api/v1/subscribers/{id}` | `subscribers.view`/`subscribers.update` | تفاصيل/تعديل |
| GET/POST | `/api/v1/subscriptions/` | `subscribers.view`/`subscribers.create` | قائمة/إنشاء اشتراك (فلاتر station_id/subscriber_id) |
| GET/PATCH | `/api/v1/subscriptions/{id}` | `subscribers.view`/`subscribers.update` | تفاصيل/تعديل (away mode يضبط away_since) |
| GET/POST | `/api/v1/meters/` | `meters.view`/`meters.manage` | قائمة/إنشاء عداد (فلاتر station/box/subscription) |
| GET/PATCH | `/api/v1/meters/{id}` | `meters.view`/`meters.manage` | تفاصيل/تعديل |

## ملاحظات تنفيذية (محدَّثة 2026-12-05)
- لا حذف مادي إلا لشرائح التعرفة؛ بقية الوحدات بالتعليق (`access_status`/`is_active`).
- خرق القيود الفريدة (رقم المحطة/الصندوق/المشترك/الجوال/الحساب/السيريال/gateway_mac) يُعاد 409 بصيغة موحدة.
