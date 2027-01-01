import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "./AuthProvider";

export function ProtectedRoute() {
  const { auth } = useAuth();
  const location = useLocation();

  if (auth.status === "loading") {
    return <p aria-live="polite" className="p-8 text-center text-sm text-muted-foreground">Restoring your session…</p>;
  }
  if (auth.status !== "authenticated" || !auth.emailVerified) {
    return <Navigate replace state={{ from: location }} to="/login" />;
  }
  return <Outlet />;
}

