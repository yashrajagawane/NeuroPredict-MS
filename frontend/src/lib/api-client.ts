export interface ApiConfiguration {
  baseUrl: string;
}

export const apiConfiguration: ApiConfiguration = {
  baseUrl: import.meta.env.VITE_API_BASE_URL ?? "/api/v1",
};

export function apiUrl(path: string, configuration = apiConfiguration): string {
  const configuredBase = configuration.baseUrl.trim();
  const route = path.trim();
  if (!configuredBase) throw new Error("API base URL must not be empty.");
  if (!route) throw new Error("API route must not be empty.");
  if (configuredBase.startsWith("//")) {
    throw new Error("API base URL must be absolute or root-relative.");
  }
  if (route.includes("\\") || /%(2f|5c)/i.test(route)) {
    throw new Error("API route must not contain encoded or literal path separators.");
  }
  if (route.startsWith("//") || /^[a-z][a-z\d+.-]*:/i.test(route)) {
    throw new Error("API route must be relative to the configured API base URL.");
  }

  const normalizedRoute = route.replace(/^\/+/, "");
  if (
    normalizedRoute
      .split(/[?#]/, 1)[0]
      ?.split("/")
      .some((segment) => {
        try {
          const decoded = decodeURIComponent(segment);
          return decoded === "." || decoded === "..";
        } catch {
          return true;
        }
      })
  ) {
    throw new Error("API route must not traverse outside the configured API base URL.");
  }

  const isAbsoluteBase = /^[a-z][a-z\d+.-]*:/i.test(configuredBase);
  if (!isAbsoluteBase && !configuredBase.startsWith("/")) {
    throw new Error("Relative API base URL must begin at the origin root.");
  }
  const base = new URL(configuredBase, globalThis.location?.origin ?? "http://localhost");
  if (isAbsoluteBase && base.protocol !== "http:" && base.protocol !== "https:") {
    throw new Error("API base URL must use HTTP or HTTPS.");
  }
  if (base.username || base.password) {
    throw new Error("API base URL must not embed credentials.");
  }
  if (base.search || base.hash) {
    throw new Error("API base URL must not contain a query string or fragment.");
  }
  base.pathname = `${base.pathname.replace(/\/+$/, "")}/`;
  return new URL(normalizedRoute, base).toString();
}
