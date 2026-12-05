-- Proposal only: do not apply without explicit approval and a backup.
-- No roles are granted this permission here; review the authorization matrix first.
INSERT INTO public.permissions (permission_id, permission_code, module_name, description)
VALUES (gen_random_uuid(), 'stations.view', 'stations', 'عرض المحطات ضمن النطاق المسموح')
ON CONFLICT (permission_code) DO NOTHING;
