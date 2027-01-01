import { useCallback, useEffect, useState } from "react";
import { BadgeCheck, Boxes } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/features/auth/AuthProvider";
import { modelApi, type RegisteredModel } from "@/features/models/model-api";

export function ModelRegistryPage() {
  const { auth } = useAuth();
  const [models, setModels] = useState<RegisteredModel[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setModels(await modelApi.list());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Model metadata could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void Promise.resolve().then(load); }, [load]);

  async function runAdminAction(action: () => Promise<RegisteredModel>, message: string) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await action();
      setNotice(message);
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Model registry action failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-6" aria-labelledby="page-title">
      <header className="max-w-3xl">
        <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-primary"><Boxes aria-hidden="true" size={17} /> Research workspace</p>
        <h1 id="page-title" tabIndex={-1} className="text-2xl font-bold tracking-tight sm:text-3xl">Model registry</h1>
        <p className="mt-3 leading-7 text-muted-foreground">Review registered model versions and provenance checksums. Model files remain on the backend.</p>
      </header>

      {auth.status === "authenticated" && auth.isAdmin && (
        <Card className="flex flex-wrap items-center justify-between gap-4 border-primary/20 bg-primary-quiet p-5">
          <div>
            <h2 className="font-semibold">Administrator actions</h2>
            <p className="mt-1 text-sm text-muted-foreground">Register the currently loaded LSTM artifact and optionally make its version active.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => void runAdminAction(() => modelApi.registerCurrent(false), "Loaded model registered.")} variant="secondary">Register current</Button>
            <Button disabled={busy} onClick={() => void runAdminAction(() => modelApi.registerCurrent(true), "Loaded model registered and activated.")}>Register and activate</Button>
          </div>
        </Card>
      )}

      {notice && <p className="rounded-md bg-emerald-50 p-3 text-sm text-emerald-900" role="status">{notice}</p>}
      {error && <p className="rounded-md bg-red-50 p-3 text-sm text-red-800" role="alert">{error}</p>}
      {loading ? <p aria-live="polite">Loading model registry…</p> : models.length === 0 ? (
        <Card className="border-dashed p-7 text-sm text-muted-foreground">No model versions have been registered yet.</Card>
      ) : (
        <div className="grid gap-3">
          {models.map((model) => (
            <Card key={model.id} className="space-y-4 p-5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h2 className="flex items-center gap-2 font-semibold">{model.model_name} <span className="font-mono text-sm font-normal">{model.model_version}</span></h2>
                  <p className="mt-1 text-xs text-muted-foreground">Registered {new Date(model.registered_at).toLocaleString()}</p>
                </div>
                <span className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold ${model.is_active ? "bg-emerald-50 text-emerald-800" : "bg-slate-100 text-slate-700"}`}>
                  {model.is_active && <BadgeCheck aria-hidden="true" size={14} />}{model.is_active ? "Active" : "Inactive"}
                </span>
              </div>
              <dl className="grid gap-3 text-xs sm:grid-cols-2">
                <div><dt className="font-semibold text-slate-700">Model SHA-256</dt><dd className="mt-1 break-all font-mono text-muted-foreground">{model.model_sha256}</dd></div>
                <div><dt className="font-semibold text-slate-700">Preprocessing SHA-256</dt><dd className="mt-1 break-all font-mono text-muted-foreground">{model.preprocessing_sha256}</dd></div>
                <div><dt className="font-semibold text-slate-700">Training data fingerprint</dt><dd className="mt-1 break-all font-mono text-muted-foreground">{model.dataset_fingerprint}</dd></div>
                <div><dt className="font-semibold text-slate-700">Intended use</dt><dd className="mt-1 text-muted-foreground">Synthetic academic demonstration only</dd></div>
              </dl>
              {auth.status === "authenticated" && auth.isAdmin && !model.is_active && (
                <Button disabled={busy} onClick={() => void runAdminAction(() => modelApi.activate(model.model_version), `Model ${model.model_version} activated.`)} variant="secondary">Activate version</Button>
              )}
              {auth.status === "authenticated" && auth.isAdmin && model.is_active && (
                <Button disabled={busy} onClick={() => void runAdminAction(() => modelApi.deactivate(model.model_version), `Model ${model.model_version} deactivated.`)} variant="secondary">Deactivate version</Button>
              )}
            </Card>
          ))}
        </div>
      )}
    </section>
  );
}
