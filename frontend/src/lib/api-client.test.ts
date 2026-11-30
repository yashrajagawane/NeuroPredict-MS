import { describe, expect, it } from "vitest";

import { apiUrl, type ApiConfiguration } from "./api-client";

describe("API URL configuration", () => {
  const configuration: ApiConfiguration = { baseUrl: "http://127.0.0.1:8000/api/v1/" };

  it("joins a relative route without duplicating slashes", () => {
    expect(apiUrl("health/live", configuration)).toBe(
      "http://127.0.0.1:8000/api/v1/health/live",
    );
  });

  it("normalizes a leading slash on the supplied route", () => {
    expect(apiUrl("/health/ready", configuration)).toBe(
      "http://127.0.0.1:8000/api/v1/health/ready",
    );
  });

  it("rejects empty or externally directed routes", () => {
    expect(() => apiUrl("", configuration)).toThrow("API route must not be empty.");
    expect(() => apiUrl("//example.com/health", configuration)).toThrow(
      "API route must be relative to the configured API base URL.",
    );
    expect(() => apiUrl("https://example.com/health", configuration)).toThrow(
      "API route must be relative to the configured API base URL.",
    );
  });

  it("rejects path traversal and malformed base URL shapes", () => {
    expect(() => apiUrl("../private", configuration)).toThrow("must not traverse");
    expect(() => apiUrl("%2e%2e/private", configuration)).toThrow("must not traverse");
    expect(() => apiUrl("health", { baseUrl: "https://api.example.test/v1?token=x" })).toThrow(
      "must not contain a query string or fragment",
    );
    expect(() => apiUrl("health", { baseUrl: "https://user:secret@api.example.test/v1" })).toThrow(
      "must not embed credentials",
    );
    expect(() => apiUrl("health", { baseUrl: "//api.example.test/v1" })).toThrow(
      "must be absolute or root-relative",
    );
  });

  it("supports a root-relative base and retains the configured API prefix", () => {
    expect(apiUrl("/health/live", { baseUrl: "/api/v1/" })).toBe(
      `${window.location.origin}/api/v1/health/live`,
    );
  });
});
