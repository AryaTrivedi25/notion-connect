// frontend/lib/api.ts
// Typed API client for Django backend (FastAPI has been eliminated).
// All calls are from the browser to Django — no Nango/Notion tokens here.

import type {
  ConnectUrlResponse,
  FetchNotionDataResponse,
  OAuthCallbackResponse,
} from "./types";

const DJANGO_URL = process.env.NEXT_PUBLIC_DJANGO_URL ?? "http://localhost:8000";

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

// ── Django — Auth & Connection Management ─────────────────────────────────────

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
 * to Django so proxy calls use the correct identifier.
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

// ── Django — Notion Data (previously FastAPI) ─────────────────────────────────

/**
 * GET /oauth/callback?connection_id=...
 * Called after Nango redirects back. Validates connection + token via proxy.
 * Now served by Django (was FastAPI /oauth/callback).
 */
export async function handleOAuthCallback(
  connectionId: string
): Promise<OAuthCallbackResponse> {
  return fetchJSON<OAuthCallbackResponse>(
    `${DJANGO_URL}/oauth/callback?connection_id=${encodeURIComponent(connectionId)}`
  );
}

/**
 * GET /notion/fetch-notion-data?connection_id=...
 * Fetches Notion pages via Nango proxy and stores them in Supabase.
 * Now served by Django (was FastAPI /notion/fetch-notion-data).
 */
export async function fetchNotionData(
  authToken: string,
  connectionId: string
): Promise<FetchNotionDataResponse> {
  return fetchJSON<FetchNotionDataResponse>(
    `${DJANGO_URL}/notion/fetch-notion-data?connection_id=${encodeURIComponent(connectionId)}`,
    {
      headers: {
        Authorization: `Token ${authToken}`,
        "Content-Type": "application/json",
      },
    }
  );
}

/**
 * GET /notion/documents?connection_id=...
 * Returns previously cached documents from Supabase (no Notion API call).
 * Now served by Django (was FastAPI /notion/documents).
 */
export async function getStoredDocuments(
  authToken: string,
  connectionId: string
): Promise<FetchNotionDataResponse> {
  return fetchJSON<FetchNotionDataResponse>(
    `${DJANGO_URL}/notion/documents?connection_id=${encodeURIComponent(connectionId)}`,
    {
      headers: {
        Authorization: `Token ${authToken}`,
        "Content-Type": "application/json",
      },
    }
  );
}
