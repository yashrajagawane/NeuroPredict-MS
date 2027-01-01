import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

import { useAuth } from "./AuthProvider";
import { authClient, isAuthConfigured } from "./neon-auth-client";

type LocationState = { from?: { pathname?: string } };

export function LoginPage() {
  const { auth, refresh } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState<"sign-in" | "sign-up" | "verify">("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [verificationCode, setVerificationCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  if (auth.status === "authenticated" && auth.emailVerified) return <Navigate replace to="/" />;
  if (!isAuthConfigured || !authClient) {
    return (
      <Card className="mx-auto mt-10 max-w-lg space-y-3 p-6">
        <h1 className="text-xl font-semibold">Research access is not configured</h1>
        <p className="text-sm text-muted-foreground">
          Set the public Neon Auth URL in the frontend environment after Auth has been enabled on the approved branch.
        </p>
      </Card>
    );
  }
  const client = authClient;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (mode === "sign-up") {
        const result = await client.signUp.email({
          name: email.split("@")[0] || "Research user",
          email,
          password,
          callbackURL: `${window.location.origin}/auth/verify`,
        });
        if (result.error) throw new Error("Registration failed.");
        setMode("verify");
        setMessage("Check your email for a verification code, then enter it below to verify your address.");
      } else if (mode === "verify") {
        const result = await client.emailOtp.verifyEmail({ email, otp: verificationCode.trim() });
        if (result.error) throw new Error("Verification failed.");
        await refresh();
        setMode("sign-in");
        setVerificationCode("");
        setMessage("Email verified. Sign in to continue if a session was not started automatically.");
      } else {
        const result = await client.signIn.email({ email, password });
        if (result.error) throw new Error("Sign-in failed.");
        await refresh();
        const from = (location.state as LocationState | null)?.from?.pathname ?? "/";
        navigate(from, { replace: true });
      }
    } catch {
      setError("We could not complete that request. Check your details, email verification, and connection, then try again.");
    } finally {
      setBusy(false);
    }
  }

  async function resendVerification() {
    setBusy(true);
    setError("");
    try {
      const result = await client.sendVerificationEmail({
        email,
        callbackURL: `${window.location.origin}/auth/verify`,
      });
      if (result.error) throw new Error("Verification email failed.");
      setMessage("If the account needs verification, a new email has been sent.");
    } catch {
      setError("We could not send a verification email. Try again later.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="mx-auto mt-8 max-w-lg p-6 sm:p-8">
      <p className="text-xs font-bold uppercase tracking-wider text-primary">Neon Managed Better Auth</p>
      <h1 className="mt-2 text-2xl font-bold">
        {mode === "sign-in" ? "Sign in" : mode === "sign-up" ? "Create research access" : "Verify email"}
      </h1>
      <p className="mt-2 text-sm leading-6 text-muted-foreground">
        Use synthetic demonstration records only. Email verification is required.
      </p>
      {mode === "verify" && <p className="text-sm leading-6 text-muted-foreground">Enter the one-time code sent to your email. Verification links are not enabled for this branch.</p>}
      <form className="mt-6 space-y-4" onSubmit={(event) => void submit(event)}>
        <label className="block text-sm font-medium" htmlFor="auth-email">
          Email
          <input
            autoComplete="email"
            className="mt-1 min-h-11 w-full rounded-lg border border-border px-3"
            id="auth-email"
            onChange={(event) => setEmail(event.target.value)}
            required
            type="email"
            value={email}
          />
        </label>
        {mode === "verify" ? (
          <label className="block text-sm font-medium" htmlFor="auth-verification-code">
            Verification code
            <input
              autoComplete="one-time-code"
              className="mt-1 min-h-11 w-full rounded-lg border border-border px-3"
              id="auth-verification-code"
              inputMode="numeric"
              onChange={(event) => setVerificationCode(event.target.value)}
              required
              value={verificationCode}
            />
          </label>
        ) : (
          <label className="block text-sm font-medium" htmlFor="auth-password">
          Password
          <input
            autoComplete={mode === "sign-in" ? "current-password" : "new-password"}
            className="mt-1 min-h-11 w-full rounded-lg border border-border px-3"
            id="auth-password"
            minLength={8}
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
          </label>
        )}
        {error && <p className="rounded-md bg-red-50 p-3 text-sm text-red-800" role="alert">{error}</p>}
        {message && <p className="rounded-md bg-teal-50 p-3 text-sm text-teal-900" role="status">{message}</p>}
        <Button className="w-full" disabled={busy} type="submit">
          {busy ? "Please wait…" : mode === "sign-in" ? "Sign in" : mode === "sign-up" ? "Create account" : "Verify email"}
        </Button>
      </form>
      {mode !== "sign-up" && (
        <button
          className="mt-4 text-sm font-semibold text-primary hover:underline"
          disabled={busy || !email}
          onClick={() => void resendVerification()}
          type="button"
        >
          Resend verification email
        </button>
      )}
      <p className="mt-5 text-sm text-muted-foreground">
        {mode === "sign-in" ? "New researcher? " : mode === "sign-up" ? "Already registered? " : "Already verified? "}
        <button
          className="font-semibold text-primary hover:underline"
          onClick={() => {
            setMode(mode === "sign-in" ? "sign-up" : "sign-in");
            setMessage("");
            setError("");
          }}
          type="button"
        >
          {mode === "sign-in" ? "Create an account" : "Sign in"}
        </button>
      </p>
      <Link className="mt-5 inline-block text-sm text-muted-foreground hover:underline" to="/">
        Return to overview
      </Link>
    </Card>
  );
}

export function VerifyEmailPage() {
  const { auth, refresh } = useAuth();
  const navigate = useNavigate();
  const [message, setMessage] = useState("Checking verified session…");

  useEffect(() => {
    let active = true;
    void refresh().finally(() => {
      if (active) setMessage("Email verification is complete. Sign in to continue, if you are not already signed in.");
    });
    return () => {
      active = false;
    };
  }, [refresh]);

  return (
    <Card className="mx-auto mt-10 max-w-lg space-y-4 p-6">
      <h1 className="text-xl font-semibold">Email verification</h1>
      <p aria-live="polite" className="text-sm text-muted-foreground">
        {auth.status === "authenticated" && auth.emailVerified ? "Your email is verified." : message}
      </p>
      <Button onClick={() => navigate("/login", { replace: true })}>Continue to sign in</Button>
    </Card>
  );
}

