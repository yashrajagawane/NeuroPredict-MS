import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Activity, Database, FileClock, UserPlus, UsersRound } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { patientApi, type Patient, type PatientDraft } from "@/features/patients/patient-api";
import { predictionHistoryApi, type SavedPrediction } from "@/features/predictions/history-api";
import { visitApi, type Visit, type VisitDraft } from "@/features/visits/visit-api";

function ErrorMessage({ children }: { children: string }) {
  return <p className="rounded-md bg-red-50 p-3 text-sm text-red-800" role="alert">{children}</p>;
}

function PageHeader({ title, description, icon: Icon }: { title: string; description: string; icon: typeof UsersRound }) {
  return (
    <header className="max-w-3xl">
      <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-primary"><Icon aria-hidden="true" size={17} /> Research workspace</p>
      <h1 id="page-title" tabIndex={-1} className="text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1>
      <p className="mt-3 leading-7 text-muted-foreground">{description}</p>
    </header>
  );
}

export function PatientManagementPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [patientDraft, setPatientDraft] = useState<PatientDraft>({
    display_label: "",
    age_at_baseline_years: null,
    sex: null,
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setPatients(await patientApi.list(search));
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Patients could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => { void Promise.resolve().then(load); }, [load]);

  async function saveLabel(patient: Patient) {
    try {
      await patientApi.update(patient.id, {
        ...patientDraft,
        display_label: patientDraft.display_label.trim(),
      });
      setEditing(null);
      await load();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Patient could not be updated.");
    }
  }

  async function deletePatient(patient: Patient) {
    if (!window.confirm(`Permanently delete ${patient.display_label}, all visits, and prediction history?`)) return;
    try {
      await patientApi.delete(patient.id);
      await load();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Patient could not be deleted.");
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Patient management" description="Manage your synthetic demonstration records." icon={UsersRound} />
      <Card className="flex flex-wrap items-end gap-4 p-5">
        <label className="min-w-52 flex-1 text-sm font-medium" htmlFor="patient-search">
          Search by synthetic label
          <input id="patient-search" className="mt-2 min-h-11 w-full rounded-lg border border-border px-3" onChange={(event) => setSearch(event.target.value)} type="search" value={search} />
        </label>
        <Button onClick={() => navigate("/patients/register")}><UserPlus aria-hidden="true" size={17} /> Register synthetic patient</Button>
      </Card>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {loading ? <p aria-live="polite">Loading patients…</p> : patients.length === 0 ? (
        <Card className="border-dashed p-7 text-sm text-muted-foreground">No synthetic patient records found. Register one to begin.</Card>
      ) : (
        <div className="grid gap-3">
          {patients.map((patient) => (
            <Card className="flex flex-wrap items-center justify-between gap-4 p-4" key={patient.id}>
              <div className="min-w-48 flex-1">
                {editing === patient.id ? (
                  <div className="grid gap-2 sm:grid-cols-3">
                    <label className="block text-xs font-medium" htmlFor={`label-${patient.id}`}>
                      Synthetic label
                      <input className="mt-1 min-h-10 w-full rounded border border-border px-2 text-sm" id={`label-${patient.id}`} onChange={(event) => setPatientDraft({ ...patientDraft, display_label: event.target.value })} value={patientDraft.display_label} />
                    </label>
                    <label className="block text-xs font-medium" htmlFor={`age-${patient.id}`}>
                      Baseline age
                      <input className="mt-1 min-h-10 w-full rounded border border-border px-2 text-sm" id={`age-${patient.id}`} max="120" min="0" onChange={(event) => setPatientDraft({ ...patientDraft, age_at_baseline_years: event.target.value ? Number(event.target.value) : null })} step="0.1" type="number" value={patientDraft.age_at_baseline_years ?? ""} />
                    </label>
                    <label className="block text-xs font-medium" htmlFor={`sex-${patient.id}`}>
                      Sex
                      <select className="mt-1 min-h-10 w-full rounded border border-border px-2 text-sm" id={`sex-${patient.id}`} onChange={(event) => setPatientDraft({ ...patientDraft, sex: event.target.value ? event.target.value as PatientDraft["sex"] : null })} value={patientDraft.sex ?? ""}>
                        <option value="">Unknown</option><option>Female</option><option>Male</option><option>Unknown</option>
                      </select>
                    </label>
                  </div>
                ) : <h2 className="font-semibold">{patient.display_label}</h2>}
                <p className="mt-1 text-xs text-muted-foreground">Age: {patient.age_at_baseline_years ?? "Unknown"} · Sex: {patient.sex ?? "Unknown"}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button onClick={() => navigate(`/patients/${patient.id}/visits`)} variant="secondary">Visits</Button>
                <Button onClick={() => navigate(`/patients/${patient.id}/prediction`)} variant="secondary">Predict</Button>
                {editing === patient.id ? (
                  <Button disabled={!patientDraft.display_label.trim()} onClick={() => void saveLabel(patient)}>Save patient</Button>
                ) : (
                  <Button onClick={() => { setEditing(patient.id); setPatientDraft({ display_label: patient.display_label, age_at_baseline_years: patient.age_at_baseline_years, sex: patient.sex }); }} variant="secondary">Edit</Button>
                )}
                <Button onClick={() => void deletePatient(patient)} variant="secondary">Delete</Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export function PatientRegistrationPage() {
  const navigate = useNavigate();
  const [label, setLabel] = useState("");
  const [age, setAge] = useState("");
  const [sex, setSex] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const patient: PatientDraft = {
      display_label: label.trim(),
      age_at_baseline_years: age ? Number(age) : null,
      sex: sex ? sex as PatientDraft["sex"] : null,
    };
    try {
      const created = await patientApi.create(patient);
      navigate(`/patients/${created.id}/visits`, { replace: true });
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Patient could not be created.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader title="Register synthetic patient" description="Use an invented display label; never enter real patient information." icon={UserPlus} />
      <Card className="max-w-2xl p-5 sm:p-7">
        <form className="grid gap-5 sm:grid-cols-2" onSubmit={(event) => void submit(event)}>
          <label className="text-sm font-medium sm:col-span-2" htmlFor="patient-label">
            Synthetic display label
            <input autoComplete="off" className="mt-1 min-h-11 w-full rounded-lg border border-border px-3" id="patient-label" maxLength={120} onChange={(event) => setLabel(event.target.value)} required value={label} />
          </label>
          <label className="text-sm font-medium" htmlFor="patient-age">
            Baseline age
            <input className="mt-1 min-h-11 w-full rounded-lg border border-border px-3" id="patient-age" max="120" min="0" onChange={(event) => setAge(event.target.value)} step="0.1" type="number" value={age} />
          </label>
          <label className="text-sm font-medium" htmlFor="patient-sex">
            Sex
            <select className="mt-1 min-h-11 w-full rounded-lg border border-border px-3" id="patient-sex" onChange={(event) => setSex(event.target.value)} value={sex}>
              <option value="">Unknown</option><option>Female</option><option>Male</option><option>Unknown</option>
            </select>
          </label>
          {error && <div className="sm:col-span-2"><ErrorMessage>{error}</ErrorMessage></div>}
          <Button className="sm:col-span-2" disabled={busy || !label.trim()} type="submit">{busy ? "Saving…" : "Create patient"}</Button>
        </form>
      </Card>
    </div>
  );
}

const symptomFields = [
  ["fatigue", "Fatigue"], ["sensory_symptom", "Sensory symptom"], ["visual_symptom", "Visual symptom"],
  ["motor_symptom", "Motor symptom"], ["brainstem_cerebellar_symptom", "Brainstem or cerebellar symptom"],
  ["periventricular_lesion", "Periventricular lesion"], ["infratentorial_lesion", "Infratentorial lesion"],
  ["spinal_cord_lesion", "Spinal cord lesion"],
] as const;
const numericFields = [
  ["days_from_baseline", "Days from baseline", "number"], ["mri_lesion_count", "MRI lesion count", "number"],
  ["new_mri_lesions", "New MRI lesions", "number"], ["edss", "EDSS", "decimal"],
] as const;
type VisitDraftValues = Record<string, string>;

function emptyVisit(number: number): VisitDraftValues {
  return { visit_number: String(number), visit_date: "" };
}

function toVisitPayload(draft: VisitDraftValues): VisitDraft {
  const result: Record<string, unknown> = { visit_number: Number(draft.visit_number), visit_date: draft.visit_date };
  for (const [key] of numericFields) result[key] = draft[key] === "" ? null : Number(draft[key]);
  for (const [key] of symptomFields) result[key] = draft[key] || null;
  result.ocb_status = draft.ocb_status || null;
  return result as VisitDraft;
}

export function PatientVisitHistoryPage() {
  const { patientId } = useParams();
  const navigate = useNavigate();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patient, setPatient] = useState<Patient | null>(null);
  const [visits, setVisits] = useState<Visit[]>([]);
  const [draft, setDraft] = useState<VisitDraftValues>(emptyVisit(1));
  const [editingId, setEditingId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const ownedPatients = await patientApi.list();
      setPatients(ownedPatients);
      if (patientId) {
        const found = ownedPatients.find((item) => item.id === patientId);
        if (!found) throw new Error("Patient not found.");
        setPatient(found);
        const rows = await visitApi.list(patientId);
        setVisits(rows);
        setDraft(emptyVisit((rows.at(-1)?.visit_number ?? 0) + 1));
      }
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Visit history could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [patientId]);

  useEffect(() => { void Promise.resolve().then(load); }, [load]);

  async function saveVisit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!patientId) return;
    setBusy(true);
    setError("");
    try {
      if (editingId) await visitApi.update(patientId, editingId, toVisitPayload(draft));
      else await visitApi.create(patientId, toVisitPayload(draft));
      setEditingId(null);
      await load();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Visit could not be saved.");
    } finally {
      setBusy(false);
    }
  }

  function editVisit(visit: Visit) {
    setEditingId(visit.id);
    const values: VisitDraftValues = {};
    for (const [key] of numericFields) values[key] = visit[key as keyof Visit] == null ? "" : String(visit[key as keyof Visit]);
    for (const [key] of symptomFields) values[key] = String(visit[key as keyof Visit] ?? "");
    values.ocb_status = visit.ocb_status ?? "";
    values.visit_number = String(visit.visit_number);
    values.visit_date = visit.visit_date;
    setDraft(values);
  }

  async function removeVisit(visit: Visit) {
    if (!patientId || !window.confirm(`Permanently delete visit ${visit.visit_number}?`)) return;
    try {
      await visitApi.delete(patientId, visit.id);
      await load();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Visit could not be deleted.");
    }
  }

  if (loading) return <p aria-live="polite">Loading patient visits…</p>;
  if (!patientId) {
    return (
      <div className="space-y-5">
        <PageHeader title="Visit history" description="Choose one of your synthetic patients to view chronological visits." icon={Activity} />
        {error && <ErrorMessage>{error}</ErrorMessage>}
        {patients.length === 0 ? <Card className="p-6 text-sm text-muted-foreground">Register a synthetic patient first.</Card> : patients.map((item) => <Card className="flex items-center justify-between gap-3 p-4" key={item.id}><span className="font-medium">{item.display_label}</span><Button onClick={() => navigate(`/patients/${item.id}/visits`)}>Open visits</Button></Card>)}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader title={`${patient?.display_label ?? "Patient"} visit history`} description="Visits are stored in chronological order and use the LSTM input field contract." icon={Activity} />
      {error && <ErrorMessage>{error}</ErrorMessage>}
      <Card className="p-5 sm:p-6">
        <h2 className="text-lg font-semibold">{editingId ? "Update visit" : "Add visit"}</h2>
        <form className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3" onSubmit={(event) => void saveVisit(event)}>
          <label className="text-sm font-medium">Visit number<input className="mt-1 min-h-10 w-full rounded border border-border px-2" min="1" onChange={(event) => setDraft({ ...draft, visit_number: event.target.value })} required type="number" value={draft.visit_number} /></label>
          <label className="text-sm font-medium">Visit date<input className="mt-1 min-h-10 w-full rounded border border-border px-2" onChange={(event) => setDraft({ ...draft, visit_date: event.target.value })} required type="date" value={draft.visit_date} /></label>
          {numericFields.map(([key, label, type]) => <label className="text-sm font-medium" key={key}>{label}<input className="mt-1 min-h-10 w-full rounded border border-border px-2" min="0" max={key === "edss" ? 10 : undefined} onChange={(event) => setDraft({ ...draft, [key]: event.target.value })} step={type === "decimal" ? "0.1" : "1"} type="number" value={draft[key] ?? ""} /></label>)}
          {symptomFields.map(([key, label]) => <label className="text-sm font-medium" key={key}>{label}<select className="mt-1 min-h-10 w-full rounded border border-border px-2" onChange={(event) => setDraft({ ...draft, [key]: event.target.value })} value={draft[key] ?? ""}><option value="">Not recorded</option><option>Yes</option><option>No</option><option>Unknown</option></select></label>)}
          <label className="text-sm font-medium">OCB status<select className="mt-1 min-h-10 w-full rounded border border-border px-2" onChange={(event) => setDraft({ ...draft, ocb_status: event.target.value })} value={draft.ocb_status ?? ""}><option value="">Not recorded</option><option>Positive</option><option>Negative</option><option>Unknown</option><option>Not_tested</option></select></label>
          <div className="flex items-end gap-2 sm:col-span-2 lg:col-span-3"><Button disabled={busy} type="submit">{busy ? "Saving…" : editingId ? "Update visit" : "Add visit"}</Button>{editingId && <Button onClick={() => { setEditingId(null); setDraft(emptyVisit(visits.length + 1)); }} type="button" variant="secondary">Cancel edit</Button>}</div>
        </form>
      </Card>
      <section aria-label="Chronological visits" className="space-y-3">
        {visits.length === 0 ? <Card className="border-dashed p-6 text-sm text-muted-foreground">No visits yet.</Card> : visits.map((visit) => <Card className="flex flex-wrap items-center justify-between gap-3 p-4" key={visit.id}><div><h2 className="font-semibold">Visit {visit.visit_number} · {visit.visit_date}</h2><p className="mt-1 text-xs text-muted-foreground">EDSS {visit.edss ?? "—"} · MRI lesions {visit.mri_lesion_count ?? "—"} · OCB {visit.ocb_status ?? "—"}</p></div><div className="flex gap-2"><Button onClick={() => editVisit(visit)} variant="secondary">Edit</Button><Button onClick={() => void removeVisit(visit)} variant="secondary">Delete</Button></div></Card>)}
      </section>
    </div>
  );
}

export function ClinicalDataEntryPage() {
  return (
    <div className="space-y-5">
      <PageHeader title="Clinical data" description="Enter only synthetic demonstrations using the model's supported visit fields." icon={Database} />
      <Card className="space-y-4 p-5"><p className="text-sm leading-6 text-muted-foreground">Baseline age and sex are stored once on the patient. Visit-level symptoms, MRI findings, OCB status, and EDSS are recorded in the visit timeline.</p><Link className="text-sm font-semibold text-primary hover:underline" to="/visits">Choose a patient and manage visits</Link></Card>
    </div>
  );
}

export function ResearchPredictionPage() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientId, setPatientId] = useState("");
  const [result, setResult] = useState<SavedPrediction | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { void patientApi.list().then(setPatients).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Patients could not be loaded.")); }, []);

  async function predict() {
    if (!patientId) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await predictionHistoryApi.create(patientId));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Prediction could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader title="Research prediction" description="Run the saved LSTM against an owned synthetic patient's recorded visits and keep an immutable history snapshot." icon={Database} />
      <Card className="max-w-2xl space-y-4 p-5">
        <label className="block text-sm font-medium" htmlFor="prediction-patient">Synthetic patient
          <select className="mt-1 min-h-11 w-full rounded-lg border border-border px-3" id="prediction-patient" onChange={(event) => setPatientId(event.target.value)} value={patientId}><option value="">Choose a patient</option>{patients.map((patient) => <option key={patient.id} value={patient.id}>{patient.display_label}</option>)}</select>
        </label>
        <Button disabled={!patientId || busy} onClick={() => void predict()}>{busy ? "Running LSTM…" : "Predict and save result"}</Button>
        {error && <ErrorMessage>{error}</ErrorMessage>}
        {result && <div className="rounded-lg bg-primary-quiet p-4" role="status"><h2 className="font-semibold">{result.predicted_class === "MS" ? "MS" : "Non-MS"}</h2><p className="mt-1 text-sm">MS { (result.probability_ms * 100).toFixed(1) }% · Non-MS { (result.probability_non_ms * 100).toFixed(1) }%</p><p className="mt-1 text-xs">Model {result.model_version} · Saved {new Date(result.created_at).toLocaleString()}</p><p className="mt-2 text-xs text-muted-foreground">Model outputs from synthetic data; not clinical risk estimates or diagnosis.</p></div>}
        <p className="text-xs leading-5 text-muted-foreground">Predictions require two to five chronological visits and an administrator-registered active model.</p>
      </Card>
    </div>
  );
}

export function PredictionHistoryPage() {
  const [predictions, setPredictions] = useState<SavedPrediction[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  useEffect(() => {
    void Promise.all([predictionHistoryApi.list(), patientApi.list()]).then(([history, patientRows]) => {
      setPredictions(history);
      setPatients(patientRows);
    }).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Prediction history could not be loaded.")).finally(() => setLoading(false));
  }, []);
  const labels = useMemo(() => new Map(patients.map((patient) => [patient.id, patient.display_label])), [patients]);

  return (
    <div className="space-y-5">
      <PageHeader title="Prediction history" description="Saved results include model checksums and an immutable snapshot of the exact synthetic model input." icon={FileClock} />
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {loading ? <p aria-live="polite">Loading prediction history…</p> : predictions.length === 0 ? <Card className="border-dashed p-6 text-sm text-muted-foreground">No saved predictions yet.</Card> : predictions.map((prediction) => <Card className="space-y-2 p-4" key={prediction.id}><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold">{labels.get(prediction.patient_id) ?? "Patient record"} · {prediction.predicted_class}</h2><p className="text-xs text-muted-foreground">{new Date(prediction.created_at).toLocaleString()} · {prediction.model_version}</p></div><p className="text-sm">MS {(prediction.probability_ms * 100).toFixed(1)}% · Non-MS {(prediction.probability_non_ms * 100).toFixed(1)}%</p></div><details className="text-xs"><summary className="cursor-pointer font-medium">View immutable input and checksums</summary><p className="mt-2 break-all">Model SHA-256: {prediction.model_sha256}</p><p className="break-all">Preprocessing SHA-256: {prediction.preprocessing_sha256}</p><pre className="mt-2 max-h-64 overflow-auto rounded bg-slate-50 p-3">{JSON.stringify(prediction.input_snapshot, null, 2)}</pre></details></Card>)}
    </div>
  );
}
