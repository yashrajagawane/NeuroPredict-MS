import { apiRequest, jsonBody } from "@/lib/api-client";

export type Patient = {
  id: string;
  display_label: string;
  age_at_baseline_years: number | null;
  sex: "Female" | "Male" | "Unknown" | null;
  created_at: string;
  updated_at: string;
};

export type PatientDraft = Pick<Patient, "display_label" | "age_at_baseline_years" | "sex">;

export const patientApi = {
  list(search = "") {
    const query = new URLSearchParams({ limit: "100", offset: "0" });
    if (search.trim()) query.set("search", search.trim());
    return apiRequest<Patient[]>(`/patients?${query}`);
  },
  get(id: string) {
    return apiRequest<Patient>(`/patients/${id}`);
  },
  create(patient: PatientDraft) {
    return apiRequest<Patient>("/patients", { method: "POST", body: jsonBody(patient) });
  },
  update(id: string, patient: Partial<PatientDraft>) {
    return apiRequest<Patient>(`/patients/${id}`, { method: "PATCH", body: jsonBody(patient) });
  },
  delete(id: string) {
    return apiRequest<void>(`/patients/${id}`, { method: "DELETE", body: jsonBody({ confirm: true }) });
  },
};

