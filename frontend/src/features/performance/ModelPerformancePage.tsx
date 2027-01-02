import { Activity, ChartNoAxesCombined, FlaskConical } from "lucide-react";

import { Card } from "@/components/ui/card";

import results from "./performance-data.json";
import rocCurves from "./roc_curves.png";

const modelNames: Record<string, string> = {
  logistic_regression: "Logistic regression",
  random_forest: "Random forest",
  hist_gradient_boosting: "Histogram gradient boosting",
  rbf_svm: "RBF SVM",
  simple_rnn: "Simple RNN",
  lstm: "LSTM",
  hybrid_rnn_lstm: "Hybrid RNN + LSTM",
};

const lstm = results.aggregate_results.find((model) => model.model === "lstm")!;
const percent = (value: number) => `${(value * 100).toFixed(1)}%`;
const score = (value: number) => value.toFixed(3);

export function ModelPerformancePage() {
  const nonMs = results.lstm_confusion_matrix[0]!;
  const ms = results.lstm_confusion_matrix[1]!;
  const metrics = [
    { label: "Accuracy", value: percent(lstm.accuracy_mean), detail: `± ${(lstm.accuracy_std * 100).toFixed(1)} percentage points` },
    { label: "Balanced accuracy", value: percent(lstm.balanced_accuracy_mean), detail: "Mean across five outer folds" },
    { label: "Sensitivity", value: percent(lstm.recall_sensitivity_mean), detail: "MS cases identified as MS" },
    { label: "Specificity", value: percent(lstm.specificity_mean), detail: "Non-MS cases identified correctly" },
    { label: "F1 score", value: percent(lstm.f1_score_mean), detail: "Precision and recall balance" },
    { label: "ROC-AUC", value: score(lstm.roc_auc_mean), detail: `± ${score(lstm.roc_auc_std)} across folds` },
  ];

  return (
    <section className="space-y-6" aria-labelledby="page-title">
      <header className="max-w-4xl space-y-3">
        <p className="flex items-center gap-2 text-sm font-semibold text-primary"><ChartNoAxesCombined aria-hidden="true" size={17} /> Research evaluation</p>
        <h1 id="page-title" tabIndex={-1} className="text-2xl font-bold tracking-tight sm:text-3xl">Model performance</h1>
        <p className="leading-7 text-muted-foreground">Recorded internal development results for the provisional LSTM and six comparison models.</p>
      </header>

      <Card className="border-amber-300 bg-amber-50 p-5 text-amber-950">
        <h2 className="font-semibold">Synthetic-data limitations</h2>
        <p className="mt-2 text-sm leading-6">These results use synthetic data with an unknown label-generation mechanism. They are not clinical validation or an independent final test. Selecting the LSTM after comparing outer-fold results introduces selection optimism. The small difference from the hybrid model does not establish statistical superiority.</p>
      </Card>

      <Card className="p-5 sm:p-6">
        <div className="flex items-center gap-2"><FlaskConical aria-hidden="true" className="text-primary" size={19} /><h2 className="text-lg font-semibold">Evaluation design</h2></div>
        <p className="mt-3 text-sm leading-6 text-muted-foreground">{results.development_patients.toLocaleString()} synthetic development patients; {results.excluded_previously_evaluated_patients} previously evaluated patients excluded. Stratified patient-level nested cross-validation used {results.outer_fold_count} outer folds and {results.inner_fold_count_per_outer} inner folds. Each patient’s visits stayed together, and preprocessing was fitted on training folds only.</p>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">Numbers below are means across the five outer folds. ± is the fold standard deviation, not a confidence interval. They are not the final model’s training score.</p>
      </Card>

      <div>
        <div className="mb-3 flex items-center gap-2"><Activity aria-hidden="true" className="text-primary" size={19} /><h2 className="text-lg font-semibold">Provisional LSTM results</h2></div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {metrics.map((metric) => <Card key={metric.label} className="p-5"><h3 className="text-sm font-medium text-muted-foreground">{metric.label}</h3><p className="mt-2 text-2xl font-bold tracking-tight">{metric.value}</p><p className="mt-1 text-xs leading-5 text-muted-foreground">{metric.detail}</p></Card>)}
        </div>
        <p className="mt-3 text-sm text-muted-foreground">Precision: {percent(lstm.precision_mean)} · PR-AUC: {score(lstm.pr_auc_mean)} · Brier score: {score(lstm.brier_score_mean)}. These are model evaluation metrics, not an individual patient’s probability.</p>
      </div>

      <Card className="p-5 sm:p-6">
        <h2 className="text-lg font-semibold">Model comparison</h2>
        <p className="mt-2 text-sm text-muted-foreground">All models used the same patient folds. Accuracy and balanced accuracy are shown as mean ± standard deviation.</p>
        <div className="mt-4 overflow-x-auto" role="region" aria-label="Model comparison table" tabIndex={0}>
          <table className="w-full min-w-[620px] text-left text-sm">
            <caption className="sr-only">Five-fold internal development comparison on synthetic data</caption>
            <thead className="border-b border-border text-xs uppercase tracking-wide text-muted-foreground"><tr><th scope="col" className="py-3 pr-4">Model</th><th scope="col" className="px-3 py-3">Accuracy</th><th scope="col" className="px-3 py-3">Balanced accuracy</th><th scope="col" className="px-3 py-3">ROC-AUC</th></tr></thead>
            <tbody>{results.aggregate_results.map((model) => <tr key={model.model} className={`border-b border-border last:border-0 ${model.model === "lstm" ? "bg-primary-quiet font-semibold" : ""}`}><th scope="row" className="py-3 pr-4">{modelNames[model.model] ?? model.model}{model.model === "lstm" && <span className="ml-2 text-xs text-primary">Provisional</span>}</th><td className="px-3 py-3">{percent(model.accuracy_mean)} ± {(model.accuracy_std * 100).toFixed(1)} pp</td><td className="px-3 py-3">{percent(model.balanced_accuracy_mean)} ± {(model.balanced_accuracy_std * 100).toFixed(1)} pp</td><td className="px-3 py-3">{score(model.roc_auc_mean)}</td></tr>)}</tbody>
          </table>
        </div>
      </Card>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card className="p-5 sm:p-6">
          <h2 className="text-lg font-semibold">LSTM confusion matrix</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">Pooled outer-fold predictions for 1,600 development patients at the fixed 0.5 threshold. Rows are actual synthetic labels; columns are predictions.</p>
          <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[320px] text-center text-sm"><caption className="sr-only">LSTM pooled out-of-fold confusion matrix, actual labels by predicted labels</caption><thead><tr><th scope="col" className="p-3 text-left">Actual label</th><th scope="col" className="p-3">Predicted Non-MS</th><th scope="col" className="p-3">Predicted MS</th></tr></thead><tbody><tr><th scope="row" className="p-3 text-left">Non-MS</th><td className="rounded-lg bg-teal-100 p-4 font-semibold">{nonMs[0]}</td><td className="rounded-lg bg-slate-100 p-4">{nonMs[1]}</td></tr><tr><th scope="row" className="p-3 text-left">MS</th><td className="rounded-lg bg-slate-100 p-4">{ms[0]}</td><td className="rounded-lg bg-teal-100 p-4 font-semibold">{ms[1]}</td></tr></tbody></table></div>
          <p className="mt-3 text-xs leading-5 text-muted-foreground">Diagonal cells are correct classifications; off-diagonal cells are errors. These are pooled predictions from the evaluation folds, not results from an independent test.</p>
        </Card>
        <Card className="p-5 sm:p-6">
          <h2 className="text-lg font-semibold">ROC curve</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">Pooled outer-fold ROC curves from the recorded experiment. The LSTM’s mean outer-fold ROC-AUC is {score(lstm.roc_auc_mean)}; pooled curve values may differ slightly from fold means.</p>
          <img className="mt-4 h-auto w-full rounded-lg border border-border bg-white" src={rocCurves} alt="Pooled out-of-fold ROC curves comparing the seven models on synthetic development patients" />
        </Card>
      </div>
      <p className="text-xs leading-5 text-muted-foreground">Source: Phase 4 nested cross-validation experiment report and machine-readable results. The model is intended for academic demonstration only and must not be used for diagnosis or treatment decisions.</p>
    </section>
  );
}
