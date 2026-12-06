ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_stations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.permissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.role_permissions ENABLE ROW LEVEL SECURITY;

CREATE POLICY users_self_or_station ON public.users FOR SELECT TO authenticated
USING (
    user_id = auth.uid()
    OR EXISTS (
        SELECT 1 FROM public.user_stations grantee
        WHERE grantee.user_id = auth.uid()
          AND grantee.can_access = true
          AND EXISTS (
              SELECT 1 FROM public.user_stations target
              WHERE target.user_id = public.users.user_id
                AND target.station_id = grantee.station_id
                AND target.can_access = true
          )
    )
);

CREATE POLICY users_super_admin_write ON public.users FOR ALL TO authenticated
USING (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true))
WITH CHECK (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true));

CREATE POLICY user_stations_scoped ON public.user_stations FOR SELECT TO authenticated
USING (
    user_id = auth.uid()
    OR EXISTS (
        SELECT 1 FROM public.user_stations grantee
        WHERE grantee.user_id = auth.uid()
          AND grantee.can_access = true
          AND grantee.station_id = public.user_stations.station_id
    )
);

CREATE POLICY user_stations_super_admin_write ON public.user_stations FOR ALL TO authenticated
USING (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true))
WITH CHECK (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true));

CREATE POLICY user_roles_scoped ON public.user_roles FOR SELECT TO authenticated
USING (
    user_id = auth.uid()
    OR EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true)
);

CREATE POLICY roles_read ON public.roles FOR SELECT TO authenticated USING (true);
CREATE POLICY permissions_read ON public.permissions FOR SELECT TO authenticated USING (true);
CREATE POLICY role_permissions_read ON public.role_permissions FOR SELECT TO authenticated USING (true);

CREATE POLICY roles_super_admin_write ON public.roles FOR ALL TO authenticated
USING (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true))
WITH CHECK (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true));

CREATE POLICY permissions_super_admin_write ON public.permissions FOR ALL TO authenticated
USING (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true))
WITH CHECK (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true));

CREATE POLICY role_permissions_super_admin_write ON public.role_permissions FOR ALL TO authenticated
USING (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true))
WITH CHECK (EXISTS (SELECT 1 FROM public.users u WHERE u.user_id = auth.uid() AND u.is_super_admin = true));
