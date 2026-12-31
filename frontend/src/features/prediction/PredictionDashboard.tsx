import { useState, type FormEvent } from "react";
import { Activity, CircleAlert, FlaskConical, Plus, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

import {
  requestPrediction,
  type OcbStatus,
  type PredictionPayload,
  type PredictionResult,
  type Sex,
  type Symptom,
  type VisitPayload,
} from "./prediction-api";

const DISCLAIMER =
  "This application uses a synthetic dataset and is developed for academic demonstration and research purposes only. Its predictions are not clinically validated and must not be used for medical diagnosis or treatment decisions.";

type VisitDraft = Record<string, string>;
const emptyVisit = (number: number): VisitDraft => ({ visit_number: String(number) });
const symptomFields = [
  ["fatigue", "Fatigue"],
  ["sensory_symptom", "Sensory symptom"],
  ["visual_symptom", "Visual symptom"],
  ["motor_symptom", "Motor symptom"],
  ["brainstem_cerebellar_symptom", "Brainstem or cerebellar symptom"],
  ["periventricular_lesion", "Periventricular lesion"],
  ["infratentorial_lesion", "Infratentorial lesion"],
  ["spinal_cord_lesion", "Spinal cord lesion"],
] as const;
const numericFields = [
  ["days_from_baseline", "Days from baseline", 0, undefined],
  ["mri_lesion_count", "MRI lesion count", 0, undefined],
  ["new_mri_lesions", "New MRI lesions", 0, undefined],
  ["edss", "EDSS", 0, 10],
] as const;

function toPayload(age: string, sex: string, visits: VisitDraft[]): PredictionPayload {
  const payload: PredictionPayload = { visits: [] };
  if (age !== "") payload.age_at_baseline_years = Number(age);
  if (sex) payload.sex = sex as Sex;
  payload.visits = visits.map((draft, index) => {
    const visit: VisitPayload = {
      visit_number: index + 1,
      visit_date: draft.visit_date ?? "",
    };
    for (const [key] of numericFields) {
      if (draft[key]) visit[key] = Number(draft[key]);
    }
    for (const [key] of symptomFields) {
      if (draft[key]) visit[key] = draft[key] as Symptom;
    }
    if (draft.ocb_status) visit.ocb_status = draft.ocb_status as OcbStatus;
    return visit;
  });
  return payload;
}

function validate(age: string, visits: VisitDraft[]): string | null {
  if (age && (!Number.isFinite(Number(age)) || Number(age) < 0 || Number(age) > 120)) {
    return "Baseline age must be between 0 and 120 years.";
  }
  if (visits.some((visit) => !visit.visit_date)) return "Enter a date for every visit.";
  const dates = visits.map((visit) => visit.visit_date ?? "");
  if (dates.some((date, index) => index > 0 && date < dates[index - 1]!)) {
    return "Visit dates must be chronological.";
  }
  for (const visit of visits) {
    for (const [key, label, min, max] of numericFields) {
      const value = visit[key];
      if (value && (!Number.isFinite(Number(value)) || Number(value) < min || (max !== undefined && Number(value) > max))) {
        return `${label} has an invalid value.`;
      }
    }
  }
  const elapsedDays = visits
    .map((visit) => visit.days_from_baseline)
    .filter((days) => days !== undefined && days !== "")
    .map(Number);
  if (elapsedDays.some((days, index) => index > 0 && days < elapsedDays[index - 1]!)) {
    return "Days from baseline must be chronological.";
  }
  return null;
}

function Field({
  label,
  id,
  children,
}: {
  label: string;
  id: string;
  children: React.ReactNode;
}) {
  return (
    <label htmlFor={id} className="block text-sm font-medium text-slate-700">
      {label}
      {children}
    </label>
  );
}

const controlClass =
  "mt-1.5 min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 shadow-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20";

function SelectField({
  id,
  label,
  value,
  options,
  onChange,
  disabled,
}: {
  id: string;
  label: string;
  value: string;
  options: readonly string[];
  onChange: (value: string) => void;
  disabled?: boolean;
}) {
  return (
    <Field id={id} label={label}>
      <select id={id} className={controlClass} disabled={disabled} value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Not entered</option>
        {options.map((option) => <option key={option} value={option}>{option === "Not_tested" ? "Not tested" : option}</option>)}
      </select>
    </Field>
  );
}

export function PredictionDashboard() {
  const [age, setAge] = useState("");
  const [sex, setSex] = useState("");
  const [visits, setVisits] = useState<VisitDraft[]>([emptyVisit(1), emptyVisit(2)]);
  const [result, setResult] = useState<PredictionResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function updateVisit(index: number, key: string, value: string) {
    setResult(null);
    setVisits((current) => current.map((visit, visitIndex) => visitIndex === index ? { ...visit, [key]: value } : visit));
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;
    const validation = validate(age, visits);
    if (validation) {
      setError(validation);
      setResult(null);
      return;
    }
    setError(null);
    setResult(null);
    setLoading(true);
    try {
      setResult(await requestPrediction(toPayload(age, sex, visits)));
    } catch (requestError) {
      const allowedMessages = [
        "Please check the visit details and try again.",
        "The demonstration model is currently unavailable.",
        "The prediction request could not be completed. Please try again.",
      ];
      setError(requestError instanceof Error && allowedMessages.includes(requestError.message)
        ? requestError.message
        : "The prediction service could not be reached. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <header className="space-y-2">
        <p className="flex items-center gap-2 text-sm font-semibold text-primary"><FlaskConical size={17} aria-hidden="true" /> Research demonstration</p>
        <h1 id="page-title" tabIndex={-1} className="text-3xl font-bold tracking-tight">MS classification</h1>
        <p className="max-w-3xl text-muted-foreground">Enter a baseline and two to five chronological visits to request a synthetic demonstration prediction.</p>
      </header>

      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(20rem,.8fr)]">
        <form onSubmit={submit} noValidate className="space-y-5">
          <Card className="p-5 sm:p-6">
            <div className="mb-5 flex items-center gap-3"><span className="rounded-xl bg-primary-quiet p-2.5 text-primary"><Activity size={20} aria-hidden="true" /></span><div><h2 className="font-semibold">Patient baseline</h2><p className="text-sm text-muted-foreground">Optional information recorded at baseline.</p></div></div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field id="baseline-age" label="Baseline age (years)"><input id="baseline-age" className={controlClass} type="number" min="0" max="120" step="any" disabled={loading} value={age} onChange={(event) => { setResult(null); setAge(event.target.value); }} /></Field>
              <SelectField id="patient-sex" label="Sex" value={sex} disabled={loading} options={["Female", "Male", "Unknown"]} onChange={(value) => { setResult(null); setSex(value); }} />
            </div>
          </Card>

          <div className="space-y-4">
            {visits.map((visit, index) => (
              <Card key={index} className="p-5 sm:p-6">
                <div className="mb-5 flex items-start justify-between gap-3">
                  <div><p className="text-xs font-bold uppercase tracking-wide text-primary">Visit {index + 1}</p><h2 className="mt-1 font-semibold">Clinical observations</h2></div>
                  {visits.length > 2 && <Button type="button" variant="secondary" size="sm" disabled={loading} aria-label={`Remove visit ${index + 1}`} onClick={() => { setResult(null); setVisits((current) => current.filter((_, currentIndex) => currentIndex !== index)); }}><Trash2 size={15} aria-hidden="true" /> Remove</Button>}
                </div>
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  <Field id={`visit-date-${index}`} label="Visit date"><input id={`visit-date-${index}`} className={controlClass} type="date" required disabled={loading} value={visit.visit_date ?? ""} onChange={(event) => updateVisit(index, "visit_date", event.target.value)} /></Field>
                  {numericFields.map(([key, label, min, max]) => <Field key={key} id={`${key}-${index}`} label={label}><input id={`${key}-${index}`} className={controlClass} type="number" min={min} max={max} disabled={loading} step={key === "edss" ? "0.5" : "1"} value={visit[key] ?? ""} onChange={(event) => updateVisit(index, key, event.target.value)} /></Field>)}
                  {symptomFields.map(([key, label]) => <SelectField key={key} id={`${key}-${index}`} label={label} value={visit[key] ?? ""} disabled={loading} options={["Yes", "No", "Unknown"]} onChange={(value) => updateVisit(index, key, value)} />)}
                  <SelectField id={`ocb_status-${index}`} label="OCB status" value={visit.ocb_status ?? ""} disabled={loading} options={["Positive", "Negative", "Unknown", "Not_tested"]} onChange={(value) => updateVisit(index, "ocb_status", value)} />
                </div>
              </Card>
            ))}
            {visits.length < 5 && <Button type="button" variant="secondary" disabled={loading} onClick={() => { setResult(null); setVisits((current) => [...current, emptyVisit(current.length + 1)]); }}><Plus size={17} aria-hidden="true" /> Add visit</Button>}
          </div>

          {error && <p role="alert" className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900"><CircleAlert className="mt-0.5 shrink-0" size={17} aria-hidden="true" />{error}</p>}
          <Button type="submit" className="min-h-12 w-full sm:w-auto" disabled={loading}>{loading ? "Generating demonstration prediction…" : "Generate prediction"}</Button>
          <p className="text-xs leading-5 text-muted-foreground">Information is sent to the demonstration API for this request and is not saved by this interface.</p>
        </form>

        <aside aria-label="Prediction result" aria-live="polite" className="xl:sticky xl:top-6">
          {result ? <ResultCard result={result} /> : <Card className="p-5 sm:p-6">
            <p className="text-xs font-bold uppercase tracking-wide text-primary">Prediction output</p>
            {loading ? <div role="status" className="mt-5 space-y-3"><p className="font-semibold">Running the demonstration model…</p><div className="h-3 animate-pulse rounded bg-slate-200" /><p className="text-sm text-muted-foreground">The response will appear here.</p></div> : <div className="mt-5"><h2 className="font-semibold">No prediction yet</h2><p className="mt-2 text-sm leading-6 text-muted-foreground">Complete the visit details and submit the form to see model outputs.</p></div>}
            <p className="mt-6 border-t border-border pt-4 text-xs leading-5 text-muted-foreground">{DISCLAIMER}</p>
          </Card>}
        </aside>
      </div>
    </div>
  );
}

function ResultCard({ result }: { result: PredictionResult }) {
  const ms = result.probabilities.MS;
  const nonMs = result.probabilities.Non_MS;
  return (
    <Card className="p-5 sm:p-6">
      <p className="text-xs font-bold uppercase tracking-wide text-primary">Demonstration result</p>
      <h2 className="mt-2 text-2xl font-bold">Predicted class: {result.predicted_class === "MS" ? "MS" : "Non-MS"}</h2>
      <p className="mt-2 text-sm text-muted-foreground">Model probabilities are outputs from this synthetic-data model. They are not verified clinical risk estimates.</p>
      <div className="mt-6 space-y-4">
        <Probability label="MS probability" value={ms} color="bg-teal-700" />
        <Probability label="Non-MS probability" value={nonMs} color="bg-slate-500" />
      </div>
      <div className="mt-6 rounded-xl bg-slate-50 p-4 text-sm"><p className="font-semibold">Model information</p><p className="mt-1 break-words text-muted-foreground">{result.model_version}</p></div>
      <p className="mt-5 border-t border-border pt-4 text-xs leading-5 text-muted-foreground">{DISCLAIMER}</p>
    </Card>
  );
}

function Probability({ label, value, color }: { label: string; value: number; color: string }) {
  const percentage = Math.max(0, Math.min(100, value * 100));
  return (
    <div>
      <div className="mb-1.5 flex justify-between gap-4 text-sm"><span>{label}</span><strong>{percentage.toFixed(1)}%</strong></div>
      <div role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Number(percentage.toFixed(1))} className="h-3 overflow-hidden rounded-full bg-slate-100"><div className={`h-full rounded-full ${color}`} style={{ width: `${percentage}%` }} /></div>
    </div>
  );
}
