BEGIN READ ONLY;
SELECT current_database(), current_user, version();
SELECT format_type(atttypid,atttypmod) AS user_id_type FROM pg_attribute
WHERE attrelid='neon_auth."user"'::regclass AND attname='id' AND NOT attisdropped;
SELECT conname,contype,pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid='neon_auth."user"'::regclass;
SELECT rolname,rolcanlogin,rolsuper,rolcreatedb,rolcreaterole,rolbypassrls FROM pg_roles
WHERE rolname IN ('neuropredict_ms_owner','neuropredict_ms_app');
SELECT tablename FROM pg_tables WHERE schemaname='public';
ROLLBACK;
