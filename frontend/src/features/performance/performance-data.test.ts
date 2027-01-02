/// <reference types="node" />
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

import data from "./performance-data.json";

describe("recorded performance data", () => {
  it("matches the checked-in nested cross-validation report", () => {
    const path = resolve(process.cwd(), "../data/reports/phase4_nested_cv/nested_cv_report.json");
    const source = JSON.parse(readFileSync(path, "utf8"));
    expect(data.aggregate_results).toEqual(source.aggregate_results);
    expect(data.lstm_confusion_matrix).toEqual(source.confusion_matrices.lstm.pooled_outer_oof);
    expect(data.development_patients).toBe(1600);
  });

  it("uses the original ROC plot", () => {
    const source = resolve(process.cwd(), "../data/reports/phase4_nested_cv/roc_curves.png");
    const copy = resolve(process.cwd(), "src/features/performance/roc_curves.png");
    expect(readFileSync(copy)).toEqual(readFileSync(source));
  });
});
