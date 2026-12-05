INSERT INTO public.permissions (permission_id, permission_code, module_name, description)
VALUES
    (gen_random_uuid(), 'users.view', 'users', 'عرض المستخدمين'),
    (gen_random_uuid(), 'users.create', 'users', 'إنشاء مستخدم'),
    (gen_random_uuid(), 'users.update', 'users', 'تعديل المستخدم وتعيين الأدوار والمحطات'),
    (gen_random_uuid(), 'settings.manage', 'settings', 'إدارة الأدوار والصلاحيات والإعدادات')
ON CONFLICT (permission_code) DO NOTHING;

INSERT INTO public.roles (role_id, role_code, role_name, description)
VALUES
    (gen_random_uuid(), 'system_admin', 'مدير النظام', 'إدارة المستخدمين والصلاحيات والإعدادات'),
    (gen_random_uuid(), 'company_admin', 'مدير شركة الكهرباء', 'إدارة المحطات والتعرفة والفوترة والتقارير'),
    (gen_random_uuid(), 'company_employee', 'موظف الشركة', 'المشتركون والقراءات والشكاوى والتحصيل'),
    (gen_random_uuid(), 'technician', 'الفني', 'العددات والأعطال والصيانة والإنذارات'),
    (gen_random_uuid(), 'subscriber', 'المشترك', 'بيانات المشترك وعداده وفواتيره وإشعاراته')
ON CONFLICT (role_code) DO NOTHING;

INSERT INTO public.role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM public.roles r
CROSS JOIN public.permissions p
WHERE (r.role_code, p.permission_code) IN (
    ('system_admin', 'users.view'),
    ('system_admin', 'users.create'),
    ('system_admin', 'users.update'),
    ('system_admin', 'settings.manage'),
    ('company_admin', 'users.view'),
    ('company_employee', 'users.view')
)
ON CONFLICT DO NOTHING;
