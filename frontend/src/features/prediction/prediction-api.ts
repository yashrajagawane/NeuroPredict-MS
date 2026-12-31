import { apiUrl } from "@/lib/api-client";

export type Sex = "Female" | "Male" | "Unknown";
export type Symptom = "Yes" | "No" | "Unknown";
export type OcbStatus = "Positive" | "Negative" | "Unknown" | "Not_tested";

export interface VisitPayload {
  visit_number: number;
  visit_date: string;
  days_from_baseline?: number;
  fatigue?: Symptom;
  sensory_symptom?: Symptom;
  visual_symptom?: Symptom;
  motor_symptom?: Symptom;
  brainstem_cerebellar_symptom?: Symptom;
  mri_lesion_count?: number;
  new_mri_lesions?: number;
  periventricular_lesion?: Symptom;
  infratentorial_lesion?: Symptom;
  spinal_cord_lesion?: Symptom;
  ocb_status?: OcbStatus;
  edss?: number;
}

export interface PredictionPayload {
  age_at_baseline_years?: number;
  sex?: Sex;
  visits: VisitPayload[];
}

export interface PredictionResult {
  predicted_class: "MS" | "Non_MS";
  probabilities: { Non_MS: number; MS: number };
  model_version: string;
  intended_use: string;
}

export async function requestPrediction(payload: PredictionPayload): Promise<PredictionResult> {
  const response = await fetch(apiUrl("predictions/ms-classification"), {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    if (response.status === 422) throw new Error("Please check the visit details and try again.");
    if (response.status === 503) throw new Error("The demonstration model is currently unavailable.");
    throw new Error("The prediction request could not be completed. Please try again.");
  }

  return (await response.json()) as PredictionResult;
}
