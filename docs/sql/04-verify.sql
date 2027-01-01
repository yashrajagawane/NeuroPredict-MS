BEGIN READ ONLY;
SELECT version_num FROM public.alembic_version;
SELECT relname,relrowsecurity,relforcerowsecurity,pg_get_userbyid(relowner) AS owner FROM pg_class
WHERE oid IN ('public.patients'::regclass,'public.visits'::regclass,'public.predictions'::regclass,'public.model_registry'::regclass);
SELECT tablename,policyname,cmd,qual,with_check FROM pg_policies WHERE schemaname='public';
SELECT grantee,table_name,privilege_type FROM information_schema.role_table_grants
WHERE grantee IN ('neuropredict_ms_app','PUBLIC') AND table_schema IN ('public','neon_auth');
SELECT rolname,rolcanlogin,rolsuper,rolcreatedb,rolcreaterole,rolbypassrls FROM pg_roles WHERE rolname='neuropredict_ms_app';
ROLLBACK;
