"use client";

// frontend/components/ConnectButton.tsx

import { useState } from "react";
import { getNotionConnectUrl, ApiError } from "@/lib/api";

interface ConnectButtonProps {
  authToken: string;
}

export function ConnectButton({ authToken }: ConnectButtonProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleConnect = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getNotionConnectUrl(authToken);
      // Redirect to Nango OAuth URL — Nango handles the full OAuth flow
      window.location.href = data.connect_url;
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Could not initiate Notion connection. Please try again.";
      setError(msg);
      setLoading(false);
    }
  };

  return (
    <div className="connect-wrapper">
      <button
        id="connect-notion-btn"
        className="connect-btn"
        onClick={handleConnect}
        disabled={loading}
        aria-busy={loading}
      >
        {loading ? (
          <span className="btn-inner">
            <span className="spinner-sm" aria-hidden="true" />
            Connecting…
          </span>
        ) : (
          <span className="btn-inner">
            <NotionIcon />
            Connect with Notion
          </span>
        )}
      </button>
      {error && (
        <p className="connect-error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

function NotionIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden="true"
    >
      <path d="M4 4h16v2H4V4zm0 5h16v2H4V9zm0 5h10v2H4v-2zm0 5h8v2H4v-2z" />
    </svg>
  );
}
