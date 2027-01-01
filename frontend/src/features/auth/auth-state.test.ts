import { describe, expect, it } from "vitest";

import { initialAuthState } from "./auth-state";

describe("authentication state", () => {
  it("starts in a session-restoration loading state", () => {
    expect(initialAuthState).toEqual({ status: "loading" });
  });
});
