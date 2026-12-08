-- ============================================================
-- R4: صلاحية الخدمة الذاتية للمشترك (subscriber.self) + منحها لدور subscriber فقط.
-- PROPOSED, NOT APPLIED. Needs the user's approval before running on the live DB.
-- النمط: بذرة phase8 (صلاحيات مُقترحة ON CONFLICT DO NOTHING).
-- تُطبَّق بعد موافقة المالك «موافق» — تُفعّل مسارات /api/v1/my/* لدور المشترك.
-- ============================================================
INSERT INTO permissions (permission_code, module_name, description) VALUES
 ('subscriber.self', 'subscribers', 'Subscriber self-service: own subscription, meter, readings, invoices, payments, complaints')
ON CONFLICT (permission_code) DO NOTHING;

INSERT INTO public.role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM public.roles r
CROSS JOIN public.permissions p
WHERE r.role_code = 'subscriber'
  AND p.permission_code = 'subscriber.self'
ON CONFLICT DO NOTHING;
