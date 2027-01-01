export type AuthState =
  | { status: "loading" }
  | { status: "not_configured" }
  | { status: "signed_out" }
  | { status: "authenticated"; subject: string; email: string; emailVerified: boolean; isAdmin: boolean };

export const initialAuthState: AuthState = { status: "loading" };
