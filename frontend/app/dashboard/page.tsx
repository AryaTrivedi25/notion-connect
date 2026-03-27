"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { fetchNotionData, ApiError } from "@/lib/api";
import { useConnection } from "@/context/ConnectionContext";
import type { NotionDocument } from "@/lib/types";

const DJANGO_AUTH_TOKEN = process.env.NEXT_PUBLIC_DJANGO_AUTH_TOKEN ?? "";

export default function DashboardPage() {
  const router = useRouter();
  const { connectionId, reset } = useConnection();
  const [docs, setDocs] = useState<NotionDocument[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchNotionData(DJANGO_AUTH_TOKEN, id);
      setDocs(result.documents);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to fetch Notion data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!connectionId) { router.replace("/"); return; }
    loadData(connectionId);
  }, [connectionId, loadData, router]);

  if (!connectionId) return null;

  return (
    <div>
      <h1>Dashboard</h1>
      <p>Connection ID: {connectionId}</p>

      <button onClick={() => loadData(connectionId)} disabled={loading}>
        {loading ? "Refreshing..." : "Refresh"}
      </button>
      {" "}
      <button onClick={() => { reset(); router.push("/"); }}>
        Disconnect
      </button>

      {error && <p style={{ color: "red" }}>{error}</p>}

      {loading && <p>Loading Notion pages...</p>}

      {!loading && docs.length === 0 && !error && (
        <p>No Notion pages found.</p>
      )}

      {docs.length > 0 && (
        <ul>
          {docs.map((doc) => (
            <li key={doc.notion_page_id}>
              <strong>{doc.title}</strong> — <code>{doc.notion_page_id}</code>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
