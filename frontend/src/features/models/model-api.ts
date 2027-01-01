import { apiRequest } from "@/lib/api-client";

export type RegisteredModel = {
  id: string;
  model_version: string;
  model_name: string;
  model_sha256: string;
  preprocessing_sha256: string;
  dataset_fingerprint: string;
  metadata: Record<string, unknown>;
  is_active: boolean;
  registered_at: string;
};

export const modelApi = {
  list() {
    return apiRequest<RegisteredModel[]>("/models");
  },
  registerCurrent(activate: boolean) {
    return apiRequest<RegisteredModel>("/models/register-current", {
      method: "POST",
      body: JSON.stringify({ activate }),
    });
  },
  activate(version: string) {
    return apiRequest<RegisteredModel>(`/models/${encodeURIComponent(version)}/activate`, {
      method: "PATCH",
    });
  },
  deactivate(version: string) {
    return apiRequest<RegisteredModel>(`/models/${encodeURIComponent(version)}/deactivate`, { method: "PATCH" });
  },
};
