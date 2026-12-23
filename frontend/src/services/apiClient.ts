import { supabase } from './supabase';

export const API_BASE_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(
  /\/$/,
  '',
);

const DEFAULT_TIMEOUT_MS = 20000;
const UPLOAD_TIMEOUT_MS = 45000;

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
  body?: unknown;
  requireAuth?: boolean;
  timeoutMs?: number;
}

export async function getAuthToken(): Promise<string> {
  const { data, error } = await supabase.auth.getSession();
  if (error || !data.session?.access_token) {
    throw new ApiError(401, 'Your session has expired. Please sign in again.');
  }
  return data.session.access_token;
}

export async function parseApiResponse<T>(
  response: Response,
  fallbackPrefix = 'Request failed',
): Promise<T> {
  const text = await response.text();
  let parsed: Record<string, unknown> = {};
  if (text) {
    try {
      parsed = JSON.parse(text) as Record<string, unknown>;
    } catch {
      parsed = { detail: text };
    }
  }

  if (!response.ok) {
    const message =
      typeof parsed.detail === 'string'
        ? parsed.detail
        : `${fallbackPrefix} with status ${response.status}`;
    throw new ApiError(response.status, message);
  }

  return parsed as T;
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number,
  networkErrMsg: string,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      throw new ApiError(408, 'Request timed out. Please check your internet connection and try again.');
    }
    throw new ApiError(0, networkErrMsg);
  } finally {
    clearTimeout(timer);
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const {
    method = 'GET',
    body,
    requireAuth = true,
    timeoutMs = DEFAULT_TIMEOUT_MS,
  } = options;

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };

  if (requireAuth) {
    headers.Authorization = `Bearer ${await getAuthToken()}`;
  }

  const response = await fetchWithTimeout(
    `${API_BASE_URL}/api/v1${path}`,
    {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    },
    timeoutMs,
    'Unable to reach the CareerPath server. Ensure the backend is running and your phone is on the same network.',
  );

  return parseApiResponse<T>(response, 'Request failed');
}

export async function apiUpload<T>(path: string, formData: FormData): Promise<T> {
  const token = await getAuthToken();

  const response = await fetchWithTimeout(
    `${API_BASE_URL}/api/v1${path}`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formData,
    },
    UPLOAD_TIMEOUT_MS,
    'Unable to upload file to CareerPath server.',
  );

  return parseApiResponse<T>(response, 'Upload failed');
}
