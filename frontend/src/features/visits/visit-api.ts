import { apiRequest, jsonBody } from "@/lib/api-client";

export type Visit = {
  id: string;
  patient_id: string;
  visit_number: number;
  visit_date: string;
  days_from_baseline: number | null;
  fatigue: string | null;
  sensory_symptom: string | null;
  visual_symptom: string | null;
  motor_symptom: string | null;
  brainstem_cerebellar_symptom: string | null;
  mri_lesion_count: number | null;
  new_mri_lesions: number | null;
  periventricular_lesion: string | null;
  infratentorial_lesion: string | null;
  spinal_cord_lesion: string | null;
  ocb_status: string | null;
  edss: number | null;
  created_at: string;
};

export type VisitDraft = Omit<Visit, "id" | "patient_id" | "created_at">;

export const visitApi = {
  list(patientId: string) {
    return apiRequest<Visit[]>(`/patients/${patientId}/visits`);
  },
  create(patientId: string, visit: VisitDraft) {
    return apiRequest<Visit>(`/patients/${patientId}/visits`, { method: "POST", body: jsonBody(visit) });
  },
  update(patientId: string, visitId: string, visit: Partial<VisitDraft>) {
    return apiRequest<Visit>(`/patients/${patientId}/visits/${visitId}`, { method: "PATCH", body: jsonBody(visit) });
  },
  delete(patientId: string, visitId: string) {
    return apiRequest<void>(`/patients/${patientId}/visits/${visitId}`, { method: "DELETE" });
  },
};

