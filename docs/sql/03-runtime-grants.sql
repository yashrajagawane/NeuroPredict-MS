BEGIN;
GRANT USAGE ON SCHEMA public TO neuropredict_ms_app;
REVOKE ALL ON public.patients,public.visits,public.predictions,public.model_registry FROM PUBLIC;
REVOKE ALL ON public.patients,public.visits,public.predictions,public.model_registry FROM neuropredict_ms_app;
GRANT SELECT,INSERT,UPDATE,DELETE ON public.patients,public.visits TO neuropredict_ms_app;
GRANT SELECT,INSERT ON public.predictions TO neuropredict_ms_app;
GRANT SELECT,INSERT,UPDATE ON public.model_registry TO neuropredict_ms_app;
-- UUIDs are application generated: no sequence grants. No neon_auth grants.
COMMIT;
