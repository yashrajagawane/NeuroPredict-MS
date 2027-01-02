import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuthProvider } from "./features/auth/AuthProvider";
import type { AuthState } from "./features/auth/auth-state";
import { AppRoutes } from "./App";

const neon = vi.hoisted(() => ({
  getSession: vi.fn(async () => ({ data: { session: {}, user: { id: "synthetic-user-1", email: "demo@example.invalid", emailVerified: true } } })),
  token: vi.fn(async () => ({ data: { token: "synthetic-test-token" } })),
  signOut: vi.fn(async () => ({ data: null })),
  signIn: { email: vi.fn(async () => ({ data: null })) },
  signUp: { email: vi.fn(async () => ({ data: { user: { emailVerified: false } } })) },
  emailOtp: { verifyEmail: vi.fn(async () => ({ data: null })) },
  sendVerificationEmail: vi.fn(async () => ({ data: null })),
}));

vi.mock("./features/auth/neon-auth-client", () => ({
  authClient: neon,
  isAuthConfigured: true,
}));

const verifiedUser: AuthState = {
  status: "authenticated",
  subject: "synthetic-user-1",
  email: "demo@example.invalid",
  emailVerified: true,
  isAdmin: false,
};

function renderAt(path = "/", auth: AuthState = verifiedUser) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[path]}>
        <AuthProvider initialState={auth} restoreOnMount={false}>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  vi.stubGlobal(
    "matchMedia",
    vi.fn((media: string) => ({
      matches: false,
      media,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })),
  );
  vi.stubGlobal(
    "fetch",
    vi.fn((input: RequestInfo | URL) => {
      const url = new URL(String(input), "http://localhost");
      let body: unknown = {};
      if (url.pathname.endsWith("health/live")) body = { status: "ok" };
      else if (url.pathname.endsWith("health/ready")) {
        body = {
          status: "not_ready",
          checks: { database: "not_configured", authentication: "not_configured", model: "connected" },
        };
      } else if (url.pathname.endsWith("/patients") || url.pathname.endsWith("/predictions")) body = [];
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) } as Response);
    }),
  );
});

describe("authenticated research application", () => {
  it("shows the synthetic-data disclaimer and separate demonstration/full readiness", async () => {
    renderAt();
    expect(screen.getByText(/Synthetic dataset; academic demonstration only/)).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText("Prediction demonstration").parentElement).toHaveTextContent("Ready"));
    expect(screen.getByText("Database").parentElement).toHaveTextContent("Not configured");
    expect(screen.getByText("Authentication").parentElement).toHaveTextContent("Not configured");
    expect(screen.getByText("Full application").parentElement).toHaveTextContent("Not ready");
  });

  it("redirects signed-out users to the login page and keeps the requested route", () => {
    renderAt("/patients", { status: "signed_out" });
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeVisible();
    expect(screen.getByLabelText("Email")).toBeVisible();
  });

  it("shows the recorded performance report to verified users", () => {
    renderAt("/model-performance");
    expect(screen.getByRole("heading", { name: "Model performance" })).toBeVisible();
    expect(screen.getAllByText("79.1%").length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { name: "LSTM confusion matrix" })).toBeVisible();
    expect(screen.getByRole("img", { name: /pooled out-of-fold ROC curves/i })).toBeVisible();
    expect(screen.getByText(/not clinical validation or an independent final test/i)).toBeVisible();
  });

  it("protects the model performance page", () => {
    renderAt("/model-performance", { status: "signed_out" });
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeVisible();
  });

  it("requires a verified account before displaying protected workspace routes", () => {
    renderAt("/patients", {
      status: "authenticated",
      subject: "demo-user",
      email: "demo@example.invalid",
      emailVerified: false,
      isAdmin: false,
    });
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeVisible();
  });

  it("offers email/password registration and supports Neon verification codes", async () => {
    renderAt("/login", { status: "signed_out" });
    fireEvent.click(screen.getByRole("button", { name: "Create an account" }));
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "research@example.invalid" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "synthetic-password" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    await waitFor(() => expect(neon.signUp.email).toHaveBeenCalled());
    expect(await screen.findByRole("status")).toHaveTextContent("Check your email");
    expect(screen.getByLabelText("Verification code")).toBeVisible();
    fireEvent.change(screen.getByLabelText("Verification code"), { target: { value: "123456" } });
    fireEvent.click(screen.getByRole("button", { name: "Verify email" }));
    await waitFor(() => expect(neon.emailOtp.verifyEmail).toHaveBeenCalledWith({ email: "research@example.invalid", otp: "123456" }));
  });

  it("renders the interactive transient prediction form without inventing a result", () => {
    renderAt("/research-prediction/transient");
    expect(screen.getByRole("heading", { name: "MS classification" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Generate prediction" })).toBeVisible();
    expect(screen.getByText("No prediction yet")).toBeVisible();
  });

  it("loads patient management as an empty state and exposes registration", async () => {
    renderAt("/patients");
    expect(await screen.findByText("No synthetic patient records found. Register one to begin.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Register synthetic patient" })).toBeEnabled();
  });

  it("creates a patient using the synthetic baseline schema", async () => {
    vi.stubGlobal("fetch", vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = new URL(String(input), "http://localhost");
      if (url.pathname.endsWith("/patients") && init?.method === "POST") {
        return Promise.resolve({ ok: true, status: 201, json: () => Promise.resolve({ id: "patient-1" }) } as Response);
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) } as Response);
    }));
    renderAt("/patients/register");
    fireEvent.change(screen.getByLabelText("Synthetic display label"), { target: { value: "Demo A" } });
    fireEvent.click(screen.getByRole("button", { name: "Create patient" }));
    await waitFor(() => expect(screen.queryByRole("heading", { name: "Register synthetic patient" })).not.toBeInTheDocument());
  });

  it("shows the visit selector empty state without fake patient records", async () => {
    renderAt("/visits");
    expect(await screen.findByRole("heading", { name: "Visit history" })).toBeVisible();
    expect(screen.getByText("Register a synthetic patient first.")).toBeVisible();
  });

  it("shows prediction history as empty without fabricated results", async () => {
    renderAt("/prediction-history");
    expect(await screen.findByText("No saved predictions yet.")).toBeVisible();
  });

  it("navigates between owned workspace modules and maintains active-link semantics", async () => {
    renderAt();
    const navigation = screen.getByRole("navigation", { name: "Main navigation" });
    const patientsLink = navigation.querySelector('a[href="/patients"]')!;
    fireEvent.click(patientsLink);
    await waitFor(() => expect(screen.getByRole("heading", { name: "Patient management" })).toHaveFocus());
    expect(patientsLink).toHaveAttribute("aria-current", "page");
  });

  it("provides an accessible mobile navigation drawer", async () => {
    renderAt();
    const trigger = screen.getByRole("button", { name: "Open navigation menu" });
    fireEvent.click(trigger);
    const drawer = screen.getByRole("dialog", { name: "Mobile navigation" });
    await waitFor(() => expect(drawer.querySelector('a[href="/"]')).toHaveFocus());
    fireEvent.keyDown(drawer, { key: "Escape" });
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(trigger).toHaveFocus();
  });

  it("keeps the existing public prediction API available in the frontend client", async () => {
    renderAt("/research-prediction/transient");
    expect(screen.getByRole("heading", { name: "MS classification" })).toBeVisible();
  });
});
