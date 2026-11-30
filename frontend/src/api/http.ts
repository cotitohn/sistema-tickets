import { texts } from "../content/texts";

export class ApiError extends Error {
  readonly status: number;
  readonly fields: Readonly<Record<string, string>>;

  constructor(
    status: number,
    detail: string,
    fields: Record<string, string> = {},
  ) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.fields = fields;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function readDetail(payload: unknown): {
  detail: string;
  fields: Record<string, string>;
} {
  if (!isRecord(payload)) {
    return { detail: texts.errors.generic, fields: {} };
  }
  if (typeof payload.detail === "string") {
    return { detail: payload.detail, fields: {} };
  }
  if (!Array.isArray(payload.detail)) {
    return { detail: texts.errors.generic, fields: {} };
  }

  const fields: Record<string, string> = {};
  const messages: string[] = [];
  for (const item of payload.detail) {
    if (!isRecord(item) || typeof item.msg !== "string") {
      continue;
    }
    messages.push(item.msg);
    if (!Array.isArray(item.loc)) {
      continue;
    }
    const field = item.loc.filter((part) => typeof part === "string").at(-1);
    if (field && field !== "body") {
      fields[field] = item.msg;
    }
  }
  return {
    detail: messages[0] ?? texts.errors.generic,
    fields,
  };
}

let csrfToken: string | null = null;

async function loadCsrf(force: boolean): Promise<string> {
  if (csrfToken && !force) {
    return csrfToken;
  }
  const response = await fetch("/api/v1/auth/csrf", { credentials: "include" });
  const payload: unknown = await response.json().catch(() => null);
  if (
    !response.ok ||
    !isRecord(payload) ||
    typeof payload.csrf_token !== "string"
  ) {
    throw new ApiError(response.status, texts.errors.session);
  }
  csrfToken = payload.csrf_token;
  return csrfToken;
}

async function send(
  path: string,
  method: string,
  body: unknown,
  csrf: string | null,
): Promise<Response> {
  const headers = new Headers({ Accept: "application/json" });
  if (body !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  if (csrf) {
    headers.set("X-CSRF-Token", csrf);
  }
  return fetch(path, {
    method,
    credentials: "include",
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
}

export async function apiRequest(
  path: string,
  method: string,
  body?: unknown,
): Promise<Response> {
  const unsafe = method !== "GET" && method !== "HEAD";
  const token = unsafe ? await loadCsrf(false) : null;
  let response = await send(path, method, body, token);
  if (!unsafe || response.status !== 403) {
    return response;
  }
  const payload: unknown = await response
    .clone()
    .json()
    .catch(() => null);
  if (readDetail(payload).detail !== "CSRF token inválido") {
    return response;
  }
  response = await send(path, method, body, await loadCsrf(true));
  return response;
}

export async function apiVoid(
  path: string,
  method: string,
  body?: unknown,
): Promise<void> {
  const response = await apiRequest(path, method, body);
  if (!response.ok) {
    throw await toError(response);
  }
}

export async function apiReadForm<T>(
  path: string,
  body: FormData,
  parse: (value: unknown) => T,
): Promise<T> {
  const token = await loadCsrf(false);
  let response = await sendForm(path, body, token);
  if (response.status === 403) {
    const payload: unknown = await response
      .clone()
      .json()
      .catch(() => null);
    if (readDetail(payload).detail === "CSRF token inválido") {
      response = await sendForm(path, body, await loadCsrf(true));
    }
  }
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const parsed = readDetail(payload);
    throw new ApiError(response.status, parsed.detail, parsed.fields);
  }
  try {
    return parse(payload);
  } catch {
    throw new ApiError(response.status, texts.errors.invalid);
  }
}

async function sendForm(
  path: string,
  body: FormData,
  csrf: string,
): Promise<Response> {
  const headers = new Headers({
    Accept: "application/json",
    "X-CSRF-Token": csrf,
  });
  return fetch(path, {
    method: "POST",
    credentials: "include",
    headers,
    body,
  });
}

export async function apiRead<T>(
  path: string,
  method: string,
  parse: (value: unknown) => T,
  body?: unknown,
): Promise<T> {
  const response = await apiRequest(path, method, body);
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const parsed = readDetail(payload);
    throw new ApiError(response.status, parsed.detail, parsed.fields);
  }
  try {
    return parse(payload);
  } catch {
    throw new ApiError(response.status, texts.errors.invalid);
  }
}

async function toError(response: Response): Promise<ApiError> {
  const payload: unknown = await response.json().catch(() => null);
  const parsed = readDetail(payload);
  return new ApiError(response.status, parsed.detail, parsed.fields);
}

export function readRecord(value: unknown): Record<string, unknown> {
  if (!isRecord(value)) {
    throw new Error("record");
  }
  return value;
}

export function readString(
  record: Record<string, unknown>,
  key: string,
): string {
  const value = record[key];
  if (typeof value !== "string") {
    throw new Error(key);
  }
  return value;
}

export function readNumber(
  record: Record<string, unknown>,
  key: string,
): number {
  const value = record[key];
  if (typeof value !== "number") {
    throw new Error(key);
  }
  return value;
}

export function readBoolean(
  record: Record<string, unknown>,
  key: string,
): boolean {
  const value = record[key];
  if (typeof value !== "boolean") {
    throw new Error(key);
  }
  return value;
}

export function readNullableNumber(
  record: Record<string, unknown>,
  key: string,
): number | null {
  const value = record[key];
  if (value === null) {
    return null;
  }
  if (typeof value !== "number") {
    throw new Error(key);
  }
  return value;
}

export function readNullableString(
  record: Record<string, unknown>,
  key: string,
): string | null {
  const value = record[key];
  if (value === null) {
    return null;
  }
  if (typeof value !== "string") {
    throw new Error(key);
  }
  return value;
}
