BEGIN;
DO $$ BEGIN
 IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='neuropredict_ms_app') THEN
 CREATE ROLE neuropredict_ms_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
 END IF;
END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'neuropredict_ms_app' AND rolcanlogin AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolinherit AND NOT rolbypassrls) THEN RAISE EXCEPTION 'Runtime role flags are not restricted; inspect before proceeding'; END IF; END $$;
DO $$ BEGIN
 IF EXISTS (SELECT FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname='neuropredict_ms_app')) THEN
 RAISE EXCEPTION 'Runtime role has memberships; inspect before proceeding';
 END IF;
END $$;
GRANT CONNECT ON DATABASE neuropredict_ms TO neuropredict_ms_app;
COMMIT;
