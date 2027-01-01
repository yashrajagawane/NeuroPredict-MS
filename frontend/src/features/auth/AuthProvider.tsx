import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { apiUrl } from "@/lib/api-client";

import { authClient, isAuthConfigured } from "./neon-auth-client";
import { initialAuthState, type AuthState } from "./auth-state";

type AuthContextValue = {
  auth: AuthState;
  refresh: () => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

function toState(data: { session: { userId?: string; token?: string } | null; user: { id: string; email: string; emailVerified?: boolean } } | null, isAdmin = false): AuthState {
  if (!data?.session || !data.user) return { status: "signed_out" };
  return {
    status: "authenticated",
    subject: data.user.id,
    email: data.user.email,
    emailVerified: data.user.emailVerified === true,
    isAdmin,
  };
}

export function AuthProvider({
  children,
  initialState,
  restoreOnMount = true,
}: {
  children: ReactNode;
  initialState?: AuthState;
  restoreOnMount?: boolean;
}) {
  const [auth, setAuth] = useState<AuthState>(
    initialState ?? (isAuthConfigured ? initialAuthState : { status: "not_configured" }),
  );

  const refresh = useCallback(async () => {
    if (!authClient) {
      setAuth({ status: "not_configured" });
      return;
    }
    try {
      const result = await authClient.getSession();
      const data = result.data as Parameters<typeof toState>[0];
      if (!data?.session || !data.user) {
        setAuth({ status: "signed_out" });
        return;
      }
      let isAdmin = false;
      const access = await authClient.token();
      if (access.data?.token) {
        try {
          const response = await fetch(apiUrl("me"), {
            headers: { Authorization: `Bearer ${access.data.token}`, Accept: "application/json" },
          });
          if (response.ok) {
            const currentUser = (await response.json()) as { is_admin?: boolean };
            isAdmin = currentUser.is_admin === true;
          }
        } catch {
          // Auth can still be restored when the app API is temporarily unavailable.
        }
      }
      setAuth(toState(data, isAdmin));
    } catch {
      setAuth({ status: "signed_out" });
    }
  }, []);

  useEffect(() => {
    if (restoreOnMount) void Promise.resolve().then(refresh);
    const refreshOnFocus = () => {
      if (document.visibilityState === "visible") void refresh();
    };
    window.addEventListener("focus", refreshOnFocus);
    document.addEventListener("visibilitychange", refreshOnFocus);
    return () => {
      window.removeEventListener("focus", refreshOnFocus);
      document.removeEventListener("visibilitychange", refreshOnFocus);
    };
  }, [refresh, restoreOnMount]);

  const signOut = useCallback(async () => {
    try {
      if (authClient) await authClient.signOut();
    } finally {
      setAuth({ status: "signed_out" });
    }
  }, []);

  const value = useMemo(() => ({ auth, refresh, signOut }), [auth, refresh, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// Context hooks are colocated here so the provider and hook share one context.
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider.");
  return value;
}

