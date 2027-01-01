import { useQuery } from "@tanstack/react-query";
import { Activity } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

import { describeCheck, getServiceHealth } from "./service-health";
import { apiRequest } from "@/lib/api-client";

export function ServiceStatusCard() {
  const health = useQuery({
    queryKey: ["service-health"],
    queryFn: ({ signal }) => getServiceHealth(signal),
    staleTime: 30_000,
  });
  const workspace = useQuery({
    queryKey: ["workspace-health"],
    queryFn: () => apiRequest<Record<string, string>>("health/workspace"),
    staleTime: 30_000,
    retry: false,
  });
  const workspaceReady = health.data?.checks.database === "connected" && health.data?.checks.authentication === "connected" && health.data?.checks.model === "connected" && workspace.data && Object.values(workspace.data).every((value) => value === "connected");

  return (
    <Card aria-labelledby="service-status-title" className="p-5 sm:p-6">
      <div className="flex items-start gap-3">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-700">
          <Activity aria-hidden="true" size={19} />
        </span>
        <div className="min-w-0 flex-1">
          <h2 id="service-status-title" className="font-semibold">
            Service status
          </h2>
          {health.isPending ? (
            <p role="status" className="mt-1 text-sm text-muted-foreground">
              Checking API availability…
            </p>
          ) : health.isError ? (
            <>
              <p role="status" className="mt-1 text-sm text-muted-foreground">
                {health.isFetching
                  ? "Retrying API status check…"
                  : "API status is unavailable. Readiness cannot be confirmed until the API responds."}
              </p>
              {!health.isFetching && (
                <dl className="mt-4 grid gap-3 sm:grid-cols-2">
                  <div><dt className="text-xs text-muted-foreground">Prediction demonstration</dt><dd className="font-semibold text-slate-700">Status unavailable</dd></div>
                  <div><dt className="text-xs text-muted-foreground">Full application</dt><dd className="font-semibold text-slate-700">Status unavailable</dd></div>
                </dl>
              )}
            </>
          ) : (
            <>
              <dl className="mt-4 grid gap-3 sm:grid-cols-3">
                <div>
                  <dt className="text-xs text-muted-foreground">API process</dt>
                  <dd className="font-semibold text-emerald-800">Available</dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Prediction demonstration</dt>
                  <dd role="status" className={`font-semibold ${health.data.checks.model === "connected" ? "text-emerald-800" : "text-amber-800"}`}>
                    {health.data.checks.model === "connected" ? "Ready" : "Not ready"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Full application</dt>
                  <dd className={`font-semibold ${workspaceReady ? "text-emerald-800" : "text-amber-800"}`}>
                    {workspaceReady ? "Ready" : "Not ready"}
                  </dd>
                </div>
              </dl>
              <p className="mt-3 text-sm leading-6 text-muted-foreground">
                {health.data.checks.model === "connected"
                  ? "The saved LSTM is loaded. Saved predictions also require an active registered model and a signed-in session."
                  : "The API responds, but the saved LSTM is unavailable; prediction requests cannot run."}
              </p>
              <dl className="mt-4 grid gap-2 border-t border-border pt-3 text-sm sm:grid-cols-3">
                <div><dt className="text-xs text-muted-foreground">Database</dt><dd className="font-medium">{describeCheck(health.data.checks.database)}</dd></div>
                <div><dt className="text-xs text-muted-foreground">Authentication</dt><dd className="font-medium">{describeCheck(health.data.checks.authentication)}</dd></div>
                <div><dt className="text-xs text-muted-foreground">Model bundle</dt><dd className="font-medium">{describeCheck(health.data.checks.model)}</dd></div>
              </dl>
              <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
                {([['session','User session'], ['patient_api','Patient data access'], ['visit_api','Visit data access'], ['registry','Model registry'], ['active_model','Active model'], ['prediction_service','Prediction prerequisites']] as const).map(([key, label]) => <div key={key}><dt className="text-xs text-muted-foreground">{label}</dt><dd>{workspace.isPending ? "Checking…" : workspace.isError ? "Unavailable" : describeCheck(workspace.data?.[key] ?? "unknown")}</dd></div>)}
              </dl>
              <p className="mt-2 text-xs text-muted-foreground">These checks confirm access and model prerequisites; they do not run a prediction.</p>
            </>
          )}
          <Button
            className="mt-3"
            size="sm"
            variant="secondary"
            type="button"
            disabled={health.isFetching}
            onClick={() => { void health.refetch(); void workspace.refetch(); }}
          >
            {health.isFetching ? "Checking…" : health.isError ? "Retry API check" : "Refresh status"}
          </Button>
        </div>
      </div>
    </Card>
  );
}
