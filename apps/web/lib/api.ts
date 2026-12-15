export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
export const DEV_WORKSPACE_ID =
  process.env.NEXT_PUBLIC_DEV_WORKSPACE_ID ?? "00000000-0000-4000-8000-000000000001";

export const DEV_AUTH_HEADERS = {
  "X-Dev-User": "phase02-ui",
  "X-Dev-Permissions": [
    "job:create",
    "cloud:execute",
    "lora:import",
    "artifact:create",
    "project:create",
    "project:export",
    "asset:create",
    "asset:review",
    "element:create",
    "element:approve",
    "rights:manage"
  ].join(",")
} as const;

export class ApiRequestError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly payload: unknown
  ) {
    super(message);
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...DEV_AUTH_HEADERS,
      ...(init.headers ?? {})
    }
  });
  const text = await response.text();
  const payload = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const message =
      payload && typeof payload === "object" && "error" in payload
        ? String((payload as { error: { message?: string } }).error.message)
        : `API request failed with ${response.status}`;
    throw new ApiRequestError(message, response.status, payload);
  }
  return payload as T;
}

export function toQuery(params: Record<string, string | number | boolean | undefined | null>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const query = search.toString();
  return query ? `?${query}` : "";
}

export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error(`Unable to read ${file.name}`));
    reader.onload = () => {
      const result = String(reader.result ?? "");
      resolve(result.slice(result.indexOf(",") + 1));
    };
    reader.readAsDataURL(file);
  });
}
