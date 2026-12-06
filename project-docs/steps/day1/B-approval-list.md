# اليوم 1 - المرحلة B: قائمة الموافقة (لم يُنفَّذ شيء)
المساعد: PSS development agent. التاريخ: 2026-12-05 23:33

## ما سيُكتب بالضبط (3 صفوف)
1. auth.users: مستخدم واحد عبر Auth Admin API. البريد: test.admin@example.com، مؤكَّد، كلمة السر من رابط الخزنة (يختارها المستخدم).
2. public.users: صف واحد: username=test_admin، full_name=Test Admin، phone=+000000000001، user_type=employee، is_super_admin=true، status=active، failed_login_attempts=0، password_hash=تجزئة عشوائية غير صالحة للدخول، user_id = معرّف auth.users نفسه.
3. public.user_roles: صف واحد: (user_id هذا المستخدم، role system_admin).

لا يُكتب أي شيء آخر.

## المخاطر
- حساب حقيقي بصلاحية كاملة (is_super_admin=true) في مشروع Supabase. سببه: إنشاء المحطات والتعرفة العامة في اليوم 2 يحتاج مديرًا أعلى حسب القرار 11. بديل: is_super_admin=false فيرى القوائم فارغة ولا ينشئ محطة.
- إن فشل إدخال القاعدة بعد إنشاء مستخدم Auth، يحذف السكربت مستخدم Auth تلقائيًا.

## التراجع
python scripts/day1_test_admin.py rollback : يحذف user_roles ثم users (username=test_admin فقط) ثم مستخدم Auth بالبريد نفسه.

## التنفيذ (بعد موافقة صريحة)
python scripts/day1_test_admin.py apply --password-file <ملف يُنشأ من الخزنة ويُحذف بعده>
