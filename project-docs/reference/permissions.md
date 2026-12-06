# الصلاحيات (Permissions)

## البداية
- التاريخ: 2026-12-04
- الوقت: 23:51:48
- آخر تحديث: 2026-12-05 02:31:59

## النموذج
- RBAC مبني على الجداول الحية: `users`، `roles`، `permissions`، `user_roles`، `role_permissions`، `user_stations`.
- لا تُثبَّت أسماء الأدوار داخل الشروط البرمجية؛ يُفحص رمز الصلاحية (`permission_code`) وقيمة `users.is_super_admin` فقط.
- القاعدة: منع الوصول افتراضيًا. مدير النظام (`is_super_admin`) يتجاوز فحص الصلاحيات، ويبقى خاضعًا لمنع تعديل حسابه هو نفسه.
- نطاق البيانات: `user_stations.can_access = true`؛ الموظف لا يرى إلا محطاته. المشترك يُقيَّد بـ `subscribers.user_id` في المراحل اللاحقة.

## رموز الصلاحيات المستخدمة حاليًا
| الرمز | الوحدة | المستخدَم في |
|---|---|---|
| `users.view` | users | `GET /api/v1/users/`، `GET /api/v1/users/{id}` |
| `users.create` | users | `POST /api/v1/users/` |
| `users.update` | users | `PATCH /api/v1/users/{id}`، `/status`، `PUT /roles`، `PUT /stations` |
| `settings.manage` | settings | `GET /api/v1/rbac/roles`، `/permissions`، `PUT /roles/{id}/permissions` |

## رموز المرحلة 5 المستخدمة في الكود (seeds مقترحة غير مطبقة)
| الرمز | الوحدة | المستخدَم في |
|---|---|---|
| `network.view` | network | قوائم/تفاصيل المحطات والمناطق والصناديق |
| `network.manage` | network | إنشاء/تعديل/تعليق المحطات والمناطق والصناديق |
| `tariffs.view` | tariffs | عرض التعرفة والشرائح |
| `tariffs.manage` | tariffs | إنشاء/تعديل التعرفة والشرائح وحذف الشرائح |
| `subscribers.view` | subscribers | عرض المشتركين والاشتراكات |
| `subscribers.create` | subscribers | إنشاء المشتركين والاشتراكات |
| `subscribers.update` | subscribers | تعديل المشتركين والاشتراكات |
| `meters.view` | meters | عرض العدادات |
| `meters.manage` | meters | إنشاء/تعديل العدادات |

ملف الـ seeds المقترح: `database/seeds/phase5_permissions.sql` (لا يُطبَّق بلا موافقة المستخدم).

> رموز إضافية متوقعة للمراحل القادمة: `subscribers.view/create/update`، `invoices.issue/void`، `payments.record`، `readings.manual_entry`، `complaints.assign`، `reports.view`. تُضاف كبيانات seeds ولا تُخترع داخل الكود.

## حماية التصعيد
- لا يمكن لغير مدير النظام منح أدوار/صلاحيات لا يملكها: يُحسب اتحاد صلاحيات الأدوار المراد منحها ويُقارن بصلاحيات المنفِّذ (`RbacService.guard_no_escalation`).
- لا يمكن تعطيل أو تعديل حساب المدير الأعلى بواسطة غيره (`RbacService.ensure_not_protected`)، ولا تعطيل الحساب الحالي.
- الخادم يتحقق من الصلاحية في كل طلب عبر `require_permission(...)` قبل أي عملية، ولا يُعتمد على إخفاء عناصر الواجهة.

## المصادقة
- Supabase Auth هو مصدر الهوية: التحقق من الـ Bearer token عبر JWT secret محلي إن وُجد، وإلا عبر `GET /auth/v1/user` (فشل مغلق).
- مفتاح `service_role` يستخدم في الخادم فقط لإنشاء مستخدمي Auth عبر `/auth/v1/admin/users`، ولا يظهر في React أو Flutter.

## RLS
- سياسات مقترحة (غير مطبقة على القاعدة الحية): `database/schema/phase4_rls.sql`.
- لا تُعطَّل RLS لحل مشكلة مؤقتة، ولا يُستخدم مفتاح الخدمة من العميل.
