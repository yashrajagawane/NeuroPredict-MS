import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuthProvider } from "@/features/auth/AuthProvider";
import type { AuthState } from "@/features/auth/auth-state";

import { ModelRegistryPage } from "./ModelRegistryPage";
import { modelApi } from "./model-api";

vi.mock("./model-api", () => ({
  modelApi: {
    list: vi.fn(),
    registerCurrent: vi.fn(),
    activate: vi.fn(),
  },
}));

const model = {
  id: "model-1",
  model_version: "lstm-demo-v1",
  model_name: "NeuroPredict-MS LSTM",
  model_sha256: "a".repeat(64),
  preprocessing_sha256: "b".repeat(64),
  dataset_fingerprint: "c".repeat(64),
  metadata: {},
  is_active: false,
  registered_at: "2026-12-31T00:00:00Z",
};

function renderPage(isAdmin: boolean) {
  const auth: AuthState = {
    status: "authenticated",
    subject: "synthetic-user",
    email: "demo@example.invalid",
    emailVerified: true,
    isAdmin,
  };
  return render(
    <MemoryRouter>
      <AuthProvider initialState={auth} restoreOnMount={false}>
        <ModelRegistryPage />
      </AuthProvider>
    </MemoryRouter>,
  );
}

describe("ModelRegistryPage", () => {
  beforeEach(() => {
    vi.mocked(modelApi.list).mockResolvedValue([model]);
  });

  it("shows registered metadata to an authenticated user without admin controls", async () => {
    renderPage(false);
    expect(await screen.findByText("lstm-demo-v1")).toBeVisible();
    expect(screen.getByText("Model SHA-256")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Register current" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Activate version" })).not.toBeInTheDocument();
  });

  it("shows registration and activation actions only to an administrator", async () => {
    renderPage(true);
    await waitFor(() => expect(screen.getByRole("button", { name: "Register current" })).toBeEnabled());
    expect(screen.getByRole("button", { name: "Register and activate" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Activate version" })).toBeVisible();
  });
});
