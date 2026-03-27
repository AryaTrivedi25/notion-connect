// frontend/lib/api.ts
// Typed API client for Django and FastAPI backends.
// All calls are from the browser to our own servers — no Nango/Notion tokens here.

import type {
  ConnectUrlResponse,
  FetchNotionDataResponse,
  OAuthCallbackResponse,
} from "./types";

const DJANGO_URL = process.env.NEXT_PUBLIC_DJANGO_URL ?? "http://localhost:8000";
const FASTAPI_URL = process.env.NEXT_PUBLIC_FASTAPI_URL ?? "http://localhost:8001";

// ── Helpers ───────────────────────────────────────────────────────────────────

async function fetchJSON<T>(
  url: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = (body as { detail?: string }).detail ?? res.statusText;
    throw new ApiError(res.status, detail);
  }

  return res.json() as Promise<T>;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

// ── Django ────────────────────────────────────────────────────────────────────

/**
 * GET /auth/notion/connect
 * Requires Django auth token in Authorization header.
 * Returns a Nango connect session token + our Django connection_id.
 */
export async function getNotionConnectUrl(
  authToken: string
): Promise<ConnectUrlResponse> {
  return fetchJSON<ConnectUrlResponse>(`${DJANGO_URL}/auth/notion/connect`, {
    headers: {
      Authorization: `Token ${authToken}`,
      "Content-Type": "application/json",
    },
  });
}

/**
 * POST /auth/notion/save-connection-id
 * After nango.auth() resolves, saves Nango's auto-assigned connectionId
 * to Django so FastAPI proxy calls use the correct identifier.
 */
export async function saveNangoConnectionId(
  authToken: string,
  nangoConnectionId: string
): Promise<{ connection_id: string }> {
  return fetchJSON<{ connection_id: string }>(
    `${DJANGO_URL}/auth/notion/save-connection-id`,
    {
      method: "POST",
      headers: {
        Authorization: `Token ${authToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ nango_connection_id: nangoConnectionId }),
    }
  );
}

// ── FastAPI ───────────────────────────────────────────────────────────────────

/**
 * GET /oauth/callback?connection_id=...
 * Called after Nango redirects back. Validates connection + token via proxy.
 */
export async function handleOAuthCallback(
  connectionId: string
): Promise<OAuthCallbackResponse> {
  return fetchJSON<OAuthCallbackResponse>(
    `${FASTAPI_URL}/oauth/callback?connection_id=${encodeURIComponent(connectionId)}`
  );
}

/**
 * GET /notion/fetch-notion-data?connection_id=...
 * Fetches Notion pages via Nango proxy and stores them in Supabase.
 */
export async function fetchNotionData(
  connectionId: string
): Promise<FetchNotionDataResponse> {
  return fetchJSON<FetchNotionDataResponse>(
    `${FASTAPI_URL}/notion/fetch-notion-data?connection_id=${encodeURIComponent(connectionId)}`
  );
}

/**
 * GET /notion/documents?connection_id=...
 * Returns previously cached documents from Supabase (no Notion API call).
 */
export async function getStoredDocuments(
  connectionId: string
): Promise<FetchNotionDataResponse> {
  return fetchJSON<FetchNotionDataResponse>(
    `${FASTAPI_URL}/notion/documents?connection_id=${encodeURIComponent(connectionId)}`
  );
}
