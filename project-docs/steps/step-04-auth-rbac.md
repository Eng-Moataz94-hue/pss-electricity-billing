# الخطوة 4: المصادقة والمستخدمون والأدوار والصلاحيات

## البداية
- التاريخ: 2026-12-05
- الوقت: 02:31:59

## الهدف
RBAC كامل من الجداول الحية + مصادقة مركزية عبر Supabase Auth + فحص صلاحية لكل طلب + نطاق محطات، دون تعديل القاعدة الحية.

## ما نُفذ
1. `app/core/config.py`: إعدادات Supabase والمدة والمصادقة مع قراءة `.env` من الجذر أو `backend/`.
2. `app/core/security.py`: bcrypt، JWT محلي/Supabase، تحقق عبر `/auth/v1/user` عند غياب الـ secret، فشل مغلق.
3. `app/models/`: نماذج `users` و`roles` و`permissions` و`user_roles` و`role_permissions` و`user_stations`.
4. `app/repositories/rbac_repository.py`: استعلامات الأدوار والصلاحيات والمحطات وقوائم المستخدمين.
5. `app/policies/rbac.py`: `AuthContext`، `require_permission()`، نطاق المحطات، منع التصعيد وحماية المدير الأعلى.
6. `app/services/`: `AuthService` (login/refresh/logout/provision) و`UserService` و`RbacService`.
7. `app/api/v1/`: `auth.py` و`users.py` و`rbac.py` و`deps.py`، وربطها في `app/main.py` مع معالجات أخطاء موحدة وCORS.
8. `backend/.env.example` و`requirements.txt`: مفاتيح وتبعيات بلا قيم.
9. ملفات مقترحة غير مطبقة: `database/seeds/phase4_rbac.sql` و`database/schema/phase4_rls.sql`.

## الملفات المتأثرة
- تعديل: `app/core/config.py`، `app/core/database.py`، `app/main.py`، `backend/.env.example`، `backend/requirements.txt`.
- إنشاء: `app/core/security.py`، `app/exceptions/api.py`، `app/models/*`، `app/schemas/{auth,user,rbac}.py`، `app/repositories/rbac_repository.py`، `app/policies/rbac.py`، `app/services/{auth,user,rbac}_service.py`، `app/api/v1/{deps,auth,users,rbac}.py`، `tests/test_phase4.py`، ملفات `database/` أعلاه.
- توثيق: `reference/{spec-summary,permissions,api,database}.md`، `03_DECISIONS.md`، `04_OPEN_ISSUES.md`، `06_TEST_REPORT.md`، `01_MASTER_PLAN.md`، `02_PROGRESS_LOG.md`، `05_HANDOFF.md`.

## الأوامر
- `python -m compileall -q backend/app`
- `python -m pytest tests -q` (من `backend/`)
- `uvicorn app.main:app --app-dir backend --reload --port 8000`

## نتائج الاختبارات
- compileall: نجح.
- استيراد التطبيق وتوليد OpenAPI: 20 مسارًا، 14 مسارًا فريدًا.
- pytest: 8 اختبارات ناجحة (صحة، /me، 403، super admin، نطاق المحطة، bcrypt، JWT، خدمات).
- لا اختبار حي للقاعدة أو Supabase Auth بسبب العقبات المسجلة.

## المشاكل
- لا يمكن حتى الآن التحقق من البنية الحية أو تنفيذ seeds/RLS على Supabase (راجع `04_OPEN_ISSUES.md`).
- `SUPABASE_JWT_SECRET` غير موجود في `.env`؛ التحقق يعتمد على استدعاء Auth API.
- لا يوجد Rate Limiting أو Idempotency بعد (مخطط لهما في المرحلة 11).
