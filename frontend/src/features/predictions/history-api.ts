import { apiRequest } from "@/lib/api-client";

export type SavedPrediction = {
  id: string;
  patient_id: string;
  predicted_class: "MS" | "Non_MS";
  probability_ms: number;
  probability_non_ms: number;
  model_version: string;
  model_sha256: string;
  preprocessing_sha256: string;
  input_snapshot: {
    age_at_baseline_years: number | null;
    sex: string | null;
    visits: Array<Record<string, string | number | null>>;
  };
  created_at: string;
};

export const predictionHistoryApi = {
  list(limit = 100, offset = 0) {
    const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    return apiRequest<SavedPrediction[]>(`/predictions?${query}`);
  },
  create(patientId: string) {
    return apiRequest<SavedPrediction>(`/patients/${patientId}/predictions`, { method: "POST" });
  },
};

