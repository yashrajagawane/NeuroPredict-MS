import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const auth = vi.hoisted(() => ({
  getSession: vi.fn(),
  token: vi.fn(),
}));

vi.mock("@/features/auth/neon-auth-client", () => ({ authClient: auth }));

import { ApiError, apiRequest } from "./api-client";

describe("authenticated API requests", () => {
  beforeEach(() => {
    auth.getSession.mockResolvedValue({ data: { session: {}, user: {} } });
    auth.token.mockResolvedValue({ data: { token: "synthetic-token" } });
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, status: 200, json: async () => [] })));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.clearAllMocks();
  });

  it("checks the SDK session before requesting the access token", async () => {
    await expect(apiRequest("/patients")).resolves.toEqual([]);
    expect(auth.getSession).toHaveBeenCalledOnce();
    expect(auth.token).toHaveBeenCalledOnce();
    const sessionOrder = auth.getSession.mock.invocationCallOrder[0];
    const tokenOrder = auth.token.mock.invocationCallOrder[0];
    expect(sessionOrder).toBeDefined();
    expect(tokenOrder).toBeDefined();
    expect(sessionOrder!).toBeLessThan(tokenOrder!);
  });

  it("does not send a request when the SDK has no restored session", async () => {
    auth.getSession.mockResolvedValue({ data: null });
    await expect(apiRequest("/patients")).rejects.toMatchObject({ status: 401 });
    expect(auth.token).not.toHaveBeenCalled();
    expect(fetch).not.toHaveBeenCalled();
  });

  it("surfaces backend rejection of an expired or invalid token", async () => {
    vi.mocked(fetch).mockResolvedValueOnce({
      ok: false,
      status: 401,
      json: async () => ({ detail: "Invalid or expired session." }),
    } as Response);
    await expect(apiRequest("/patients")).rejects.toEqual(
      expect.objectContaining<ApiError>({
        name: "ApiError",
        message: "Invalid or expired session.",
        status: 401,
      }),
    );
  });
});
