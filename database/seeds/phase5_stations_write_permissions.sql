-- Proposal only; do not apply without explicit approval and backup.
-- No role grants are made by this proposal.
INSERT INTO public.permissions (permission_id, permission_code, module_name, description)
VALUES
    (gen_random_uuid(), 'stations.create', 'stations', 'إنشاء محطة'),
    (gen_random_uuid(), 'stations.update', 'stations', 'تعديل المحطات المسموح بها')
ON CONFLICT (permission_code) DO NOTHING;
