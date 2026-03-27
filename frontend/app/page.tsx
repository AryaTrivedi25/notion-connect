"use client";

import { useState } from "react";
import Nango from "@nangohq/frontend";
import { getNotionConnectUrl, saveNangoConnectionId, ApiError } from "@/lib/api";

const DJANGO_AUTH_TOKEN = process.env.NEXT_PUBLIC_DJANGO_AUTH_TOKEN ?? "";

export default function HomePage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleConnect = async () => {
    setLoading(true);
    setError(null);

    try {
      // Step 1: Get a Nango connect session token from Django
      const data = await getNotionConnectUrl(DJANGO_AUTH_TOKEN);

      // Step 2: Open Notion OAuth popup via Nango SDK
      // The session token lets Nango handle auth without exposing secrets.
      // nango.auth() resolves only after the user completes or cancels OAuth.
      const nango = new Nango({ connectSessionToken: data.connect_session_token });
      const result = await nango.auth("notion");

      // Step 3: Save the Nango-assigned connectionId back to Django
      // (Nango auto-generates the connection_id with session tokens)
      await saveNangoConnectionId(DJANGO_AUTH_TOKEN, result.connectionId);

      // Step 4: Proceed to callback with the confirmed Nango connection_id
      window.location.href = `/oauth/callback?connection_id=${result.connectionId}`;
    } catch (err: unknown) {
      if (err && typeof err === "object" && "error" in err) {
        const nangoErr = err as { error: string; description?: string };
        setError(nangoErr.error === "cancelled"
          ? "Connection cancelled."
          : (nangoErr.description ?? nangoErr.error));
      } else {
        setError(err instanceof ApiError ? err.message : "Something went wrong.");
      }
      setLoading(false);
    }
  };

  return (
    <div>
      <h1>Notion Integration</h1>
      <button onClick={handleConnect} disabled={loading}>
        {loading ? "Connecting..." : "Connect with Notion"}
      </button>
      {error && <p style={{ color: "red" }}>{error}</p>}
    </div>
  );
}
