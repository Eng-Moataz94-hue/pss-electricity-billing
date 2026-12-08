-- ربط الصلاحيات بالأدوار (يُطبَّق بعد ملفات الصلاحيات). ON CONFLICT DO NOTHING.
INSERT INTO public.role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM public.roles r CROSS JOIN public.permissions p
WHERE r.role_code = 'system_admin'
   OR (r.role_code = 'company_admin' AND p.permission_code NOT IN ('users.create','users.update','settings.manage'))
   OR (r.role_code = 'company_employee' AND p.permission_code IN (
        'users.view','network.view','tariffs.view','subscribers.view','subscribers.create','subscribers.update',
        'meters.view','meters.manage','billing.view','readings.view','readings.manual_entry','invoices.view','payments.view',
        'payments.record','complaints.view','complaints.manage','issues.view','maintenance.view','alerts.view','reports.view'))
   OR (r.role_code = 'technician' AND p.permission_code IN (
        'network.view','meters.view','readings.view','readings.manual_entry','issues.view','issues.manage',
        'maintenance.view','maintenance.manage','alerts.view','alerts.manage'))
ON CONFLICT DO NOTHING;
