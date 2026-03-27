"use client";

// frontend/context/ConnectionContext.tsx
// Stores connection_id and status across the OAuth flow.
// Persists connection_id to sessionStorage so callbacks survive page reloads.

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import type { ConnectionStatus } from "@/lib/types";

interface ConnectionContextValue {
  connectionId: string | null;
  status: ConnectionStatus;
  setConnectionId: (id: string) => void;
  setStatus: (s: ConnectionStatus) => void;
  reset: () => void;
}

const ConnectionContext = createContext<ConnectionContextValue | null>(null);

const SESSION_KEY = "notion_connection_id";

export function ConnectionProvider({ children }: { children: React.ReactNode }) {
  const [connectionId, setConnectionIdState] = useState<string | null>(null);
  const [status, setStatus] = useState<ConnectionStatus>("idle");

  // Rehydrate from sessionStorage on mount
  useEffect(() => {
    const stored = sessionStorage.getItem(SESSION_KEY);
    if (stored) {
      setConnectionIdState(stored);
      setStatus("connected");
    }
  }, []);

  const setConnectionId = useCallback((id: string) => {
    sessionStorage.setItem(SESSION_KEY, id);
    setConnectionIdState(id);
  }, []);

  const reset = useCallback(() => {
    sessionStorage.removeItem(SESSION_KEY);
    setConnectionIdState(null);
    setStatus("idle");
  }, []);

  return (
    <ConnectionContext.Provider
      value={{ connectionId, status, setConnectionId, setStatus, reset }}
    >
      {children}
    </ConnectionContext.Provider>
  );
}

export function useConnection() {
  const ctx = useContext(ConnectionContext);
  if (!ctx) throw new Error("useConnection must be used inside ConnectionProvider");
  return ctx;
}
