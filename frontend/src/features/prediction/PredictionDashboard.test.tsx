import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PredictionDashboard } from "./PredictionDashboard";

const success = {
  predicted_class: "MS",
  probabilities: { Non_MS: 0.23, MS: 0.77 },
  model_version: "lstm-demo-v1",
  intended_use: "Synthetic technical demonstration only; not clinical diagnosis or validation.",
};

function fillRequiredDates() {
  const dates = screen.getAllByLabelText("Visit date");
  fireEvent.change(dates[0]!, { target: { value: "2020-01-01" } });
  fireEvent.change(dates[1]!, { target: { value: "2020-06-01" } });
}

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => success }));
});

describe("prediction dashboard", () => {
  it("submits the backend request schema and displays class, probabilities, and model version", async () => {
    render(<PredictionDashboard />);
    fillRequiredDates();
    fireEvent.change(screen.getByLabelText("Baseline age (years)"), { target: { value: "42" } });
    fireEvent.change(screen.getAllByLabelText("Fatigue")[0]!, { target: { value: "Unknown" } });
    fireEvent.change(screen.getAllByLabelText("OCB status")[1]!, { target: { value: "Not_tested" } });
    fireEvent.click(screen.getByRole("button", { name: "Generate prediction" }));

    await screen.findByRole("heading", { name: "Predicted class: MS" });
    const [requestUrl, requestInit] = vi.mocked(fetch).mock.calls[0]!;
    expect(requestUrl).toBe("http://localhost:3000/api/v1/predictions/ms-classification");
    expect(requestInit?.method).toBe("POST");
    expect(JSON.parse(String(requestInit?.body))).toEqual({
        age_at_baseline_years: 42,
        visits: [
          { visit_number: 1, visit_date: "2020-01-01", fatigue: "Unknown" },
          { visit_number: 2, visit_date: "2020-06-01", ocb_status: "Not_tested" },
        ],
      });
    expect(screen.getByText("77.0%")).toBeVisible();
    expect(screen.getByText("23.0%")).toBeVisible();
    expect(screen.getByText("lstm-demo-v1")).toBeVisible();
    expect(screen.getByText(/synthetic dataset/)).toBeVisible();
  });

  it("prevents submission for missing dates and supports visit add and remove", () => {
    render(<PredictionDashboard />);
    fireEvent.click(screen.getByRole("button", { name: "Generate prediction" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Enter a date for every visit");
    expect(fetch).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Add visit" }));
    expect(screen.getAllByLabelText("Visit date")).toHaveLength(3);
    expect(screen.getAllByLabelText("Visit date")[0]!.closest("form")?.querySelectorAll('input[type="date"]')).toHaveLength(3);
    fireEvent.click(screen.getByRole("button", { name: "Remove visit 3" }));
    expect(screen.getAllByLabelText("Visit date")[0]!.closest("form")?.querySelectorAll('input[type="date"]')).toHaveLength(2);
  });

  it("rejects out-of-order dates and out-of-range ages before making a request", () => {
    render(<PredictionDashboard />);
    fireEvent.change(screen.getAllByLabelText("Visit date")[0]!, { target: { value: "2021-06-01" } });
    fireEvent.change(screen.getAllByLabelText("Visit date")[1]!, { target: { value: "2020-06-01" } });
    fireEvent.click(screen.getByRole("button", { name: "Generate prediction" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Visit dates must be chronological");
    fireEvent.change(screen.getByLabelText("Baseline age (years)"), { target: { value: "121" } });
    fireEvent.change(screen.getAllByLabelText("Visit date")[0]!, { target: { value: "2020-01-01" } });
    fireEvent.change(screen.getAllByLabelText("Visit date")[1]!, { target: { value: "2020-06-01" } });
    fireEvent.click(screen.getByRole("button", { name: "Generate prediction" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Baseline age must be between");
    expect(fetch).not.toHaveBeenCalled();
  });

  it("shows loading and prevents duplicate submissions", async () => {
    let resolveRequest!: (value: Response) => void;
    vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>((resolve) => { resolveRequest = resolve; })));
    render(<PredictionDashboard />);
    fillRequiredDates();
    fireEvent.click(screen.getByRole("button", { name: "Generate prediction" }));
    expect(screen.getByRole("status")).toHaveTextContent("Running the demonstration model");
    const submit = screen.getByRole("button", { name: /Generating demonstration/ });
    expect(submit).toBeDisabled();
    expect(fetch).toHaveBeenCalledTimes(1);
    resolveRequest({ ok: true, json: async () => success } as Response);
    await waitFor(() => expect(screen.getByText("lstm-demo-v1")).toBeVisible());
  });

  it.each([
    [422, "Please check the visit details"],
    [503, "demonstration model is currently unavailable"],
    [500, "request could not be completed"],
  ])("shows a safe message for HTTP %s without exposing response details", async (status, message) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status, text: async () => "sensitive detail" }));
    render(<PredictionDashboard />);
    fillRequiredDates();
    fireEvent.click(screen.getByRole("button", { name: "Generate prediction" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(message);
    expect(screen.queryByText("sensitive detail")).not.toBeInTheDocument();
  });

  it("shows a generic network error and does not persist form values", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("private input leaked")));
    render(<PredictionDashboard />);
    fillRequiredDates();
    fireEvent.click(screen.getByRole("button", { name: "Generate prediction" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("prediction service could not be reached");
    expect(screen.queryByText("private input leaked")).not.toBeInTheDocument();
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });
});
