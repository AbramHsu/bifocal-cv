export interface ApiErrorPayload {
  code?: unknown;
  message?: unknown;
  issues?: unknown;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly issues: unknown[];

  constructor(status: number, code: string, message: string, issues: unknown[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.issues = issues;
  }
}

function parseError(body: unknown): { code: string; message: string; issues: unknown[] } | null {
  if (typeof body !== "object" || body === null) {
    return null;
  }
  const error = (body as { error?: ApiErrorPayload }).error;
  if (typeof error !== "object" || error === null) {
    return null;
  }
  return {
    code: typeof error.code === "string" && error.code ? error.code : "http_error",
    message:
      typeof error.message === "string" && error.message
        ? error.message
        : "请求失败，请稍后重试。",
    issues: Array.isArray(error.issues) ? error.issues : [],
  };
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  // FormData bodies need the browser-generated multipart boundary; only JSON
  // bodies get an explicit content type.
  if (init?.body !== undefined && !(init.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  let response: Response;
  try {
    response = await fetch(path, { ...init, headers });
  } catch {
    throw new ApiError(
      0,
      "network_error",
      "无法连接到本地服务，请确认后端已经启动。",
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    const parsed = parseError(body);
    if (parsed) {
      throw new ApiError(response.status, parsed.code, parsed.message, parsed.issues);
    }
    throw new ApiError(
      response.status,
      "http_error",
      `请求失败（${response.status}）。`,
    );
  }

  return body as T;
}

export function messageOf(error: unknown): string {
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return "发生了未知错误。";
}
