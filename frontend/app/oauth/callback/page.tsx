"use client";

import { useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { handleOAuthCallback, ApiError } from "@/lib/api";
import { useConnection } from "@/context/ConnectionContext";

function CallbackContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { setConnectionId, setStatus } = useConnection();
  const [message, setMessage] = useState("Completing Notion connection...");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const connectionId = searchParams.get("connection_id");
    if (!connectionId) {
      setError("No connection_id in URL.");
      return;
    }
    (async () => {
      try {
        const result = await handleOAuthCallback(connectionId);
        if (!result.valid) {
          setError(result.message);
          return;
        }
        setConnectionId(connectionId);
        setStatus("connected");
        setMessage("Connected! Redirecting to dashboard...");
        setTimeout(() => router.push("/dashboard"), 1500);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "OAuth validation failed.");
        setStatus("error");
      }
    })();
  }, [searchParams, router, setConnectionId, setStatus]);

  if (error) {
    return (
      <div>
        <p style={{ color: "red" }}>{error}</p>
        <button onClick={() => router.push("/")}>Go back</button>
      </div>
    );
  }

  return <p>{message}</p>;
}

export default function CallbackPage() {
  return (
    <Suspense fallback={<p>Loading...</p>}>
      <CallbackContent />
    </Suspense>
  );
}
