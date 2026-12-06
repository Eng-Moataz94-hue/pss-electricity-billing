# قاعدة البيانات (Database)

## البداية
- التاريخ: 2026-12-04
- الوقت: 23:51:48
- آخر تحديث: 2026-12-05 21:46:22

## المرجع والحالة
- المرجع المعتمد: **البنية الحية نفسها** (Session pooler، قراءة فقط)؛ تطابق عددياً مع قسم "قاعدة البيانات الحية" في الـPDF: 33 جدولاً، 379 عموداً، 93 FK، 151 قيداً.
- تم التحقق: `SELECT 1` → 1؛ `public` → 33 جدولاً؛ RLS مفعّل على 33/33 جدولاً؛ **عدد policies = 0** (لا توجد سياسات؛ الخادم يتحقق بنفسه عبر `service_role` + RBAC).
- البيانات: كل الجداول فارغة (صفر صفوف). لا توجد أدوار/صلاحيات/مستخدمين/محطات حقيقية بعد.
- لم يُنفَّذ أي CREATE/ALTER/INSERT/GRANT/سياسة على القاعدة الحية. أي مقترح في `database/` يبقى مقترحاً حتى موافقة المستخدم.

## أسماء الأعمدة الفعلية (حسب information_schema — المرجع عند أي خلاف مع الكود)
| الجدول | الأعمدة (بالترتيب) |
|---|---|
| `stations` | `station_id` uuid PK, `station_code` varchar(20) UNIQUE NN, `station_name` varchar(120) NN, `city` varchar(60), `complaints_phone` varchar(20), `grace_period_days` int4, `access_status` varchar(20) NN, `suspended_reason` text, `suspended_at` timestamptz, `suspended_by_user_id` uuid FK→users, `created_at` timestamptz |
| `areas` | `area_id` uuid PK, `station_id` uuid FK NN, `area_code` varchar(30) NN, `area_name` varchar(100) NN, `parent_area_id` uuid FK→areas, `is_active` bool NN |
| `distribution_boxes` | `box_id` uuid PK, `station_id` uuid FK NN, `area_id` uuid FK, `box_code` varchar(50) UNIQUE NN, `area_name` varchar(100) NN, `neighborhood` varchar(100) NN, `street_address` text NN, `cable_type` varchar(20) NN, `gateway_mac` varchar(17) UNIQUE, `gps_lat` numeric(10,7), `gps_lng` numeric(10,7), `feeder_meter_id` uuid FK→meters |
| `users` | `user_id` uuid PK, `username` varchar(60) UNIQUE NN, `password_hash` text NN, `full_name` varchar(150) NN, `phone` varchar(20) UNIQUE NN, `user_type` varchar(20) NN, `is_super_admin` bool NN, `trusted_device_uuid` varchar(100) UNIQUE, `max_cash_custody_limit` numeric(14,2), `current_cash_custody` numeric(14,2), `mfa_enabled` bool, `mfa_secret` varchar(64), `failed_login_attempts` **int2 NN**, `locked_until` timestamptz, `status` varchar(20) **قابل للـ NULL**, `password_changed_at` timestamptz, `created_at` timestamptz |
| `user_stations` | `user_id` uuid FK, `station_id` uuid FK, `can_access` bool NN, `is_default` bool NN, `granted_by_user_id` uuid FK NN, `granted_at` timestamptz NN؛ PK مركّب `(user_id, station_id, granted_by_user_id)` |

> ملاحظة: لا يوجد عمود `area_id` في `stations`؛ ولا `box_name` في `distribution_boxes`. الكود الذي يستخدم هذه الأسماء يجب تصحيحه.

## نماذج المرحلة 4 (تطابق الجداول الحية كما وردت في الـPDF)
| الجدول | النموذج | ملاحظة |
|---|---|---|
| `users` | `app/models/user.py::User` | لا يُعاد `password_hash` في أي استجابة |
| `roles` | `app/models/rbac.py::Role` | `role_code` فريد |
| `permissions` | `app/models/rbac.py::Permission` | `permission_code` فريد |
| `user_roles` | `app/models/rbac.py::UserRole` | PK مركّب `(user_id, role_id)` |
| `role_permissions` | `app/models/rbac.py::RolePermission` | PK مركّب `(role_id, permission_id)` |
| `user_stations` | `app/models/rbac.py::UserStation` | PK مركّب `(user_id, station_id, granted_by_user_id)` |

## ملفات مقترحة (غير مطبقة)
- `database/seeds/phase4_rbac.sql`: الأدوار والصلاحيات الأساسية وربطها.
- `database/schema/phase4_rls.sql`: سياسات RLS مقترحة لجداول المصادقة/RBAC.
- لا تُطبَّق هذه الملفات قبل التحقق من البنية الحية والحصول على صلاحية GRANT/CREATE POLICY.

## قواعد ملزمة
- `numeric` للقيم المالية، UTC للتخزين، لا حذف للسجلات المالية، ولا تعديل لأسماء الجداول/الأعمدة.
- الفهارس المستقبلية الحرجة: `meter_readings(meter_id, recorded_at)`.
- الأعمدة متعددة الأشكال (`ticket_status_history.ticket_id`، `tamper_audit_ledger.entity_id`، `notifications.reference_id`) بلا FK عن قصد.

## نماذج المرحلة 5 (مطابقة للبنية الحية، 2026-12-05)
| الجدول | النموذج | ملاحظة |
|---|---|---|
| `stations` | `app/models/station.py::Station` | بلا `area_id`؛ الحذف بالتعليق `access_status` |
| `areas` | `app/models/area.py::Area` | أب اختياري بمنع الدورات، تعطيل بـ `is_active` |
| `distribution_boxes` | `app/models/distribution_box.py::DistributionBox` | بلا `box_name`؛ `gateway_mac` فريد |
| `tariffs` | `app/models/tariff.py::Tariff` | `station_id` فارغ = تعرفة عامة |
| `tariff_slabs` | `app/models/tariff.py::TariffSlab` | `to_kwh` فارغ = شريحة مفتوحة |
| `subscribers` | `app/models/subscriber.py::Subscriber` | `user_id` اختياري فريد |
| `subscriptions` | `app/models/subscription.py::Subscription` | `away_since` يضبطه الخادم |
| `meters` | `app/models/meter.py::Meter` | عداد المغذي بلا اشتراك |

- تصحيح `models/user.py`: `status` يقبل NULL و`failed_login_attempts` نوعه `SmallInteger` (مطابقة الحي).
- ملف seeds مقترح جديد: `database/seeds/phase5_permissions.sql` (غير مطبق).
