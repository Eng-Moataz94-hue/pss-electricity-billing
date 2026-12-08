-- ============================================================
-- منحة لمرة واحدة (R3): إضافة meters.manage لدور company_employee على القاعدة الحية.
-- PROPOSED, NOT APPLIED. Needs the user's approval before running on the live DB.
-- السبب: phase_roles_mapping.sql يُعاد تطبيقه عند البذر من الصفر فقط،
-- أما صفوف role_permissions الحالية فتحتاج هذا الإدراج المباشر (idempotent).
-- طبّقه بعد موافقة المالك «موافق» ثم تحقق:
--   SELECT p.permission_code FROM role_permissions rp
--   JOIN permissions p ON p.permission_id = rp.permission_id
--   JOIN roles r ON r.role_id = rp.role_id
--   WHERE r.role_code = 'company_employee' AND p.permission_code = 'meters.manage';
-- ============================================================
INSERT INTO public.role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM public.roles r
CROSS JOIN public.permissions p
WHERE r.role_code = 'company_employee'
  AND p.permission_code = 'meters.manage'
ON CONFLICT DO NOTHING;
