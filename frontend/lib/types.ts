// frontend/lib/types.ts
// Shared TypeScript types across the frontend

export interface NotionDocument {
  notion_page_id: string;
  title: string;
  connection_id: string;
  user_id?: string | null;
  content?: Record<string, unknown> | null;
}

export interface FetchNotionDataResponse {
  connection_id: string;
  documents: NotionDocument[];
  total: number;
  stored_in_db: boolean;
}

export interface OAuthCallbackResponse {
  connection_id: string;
  provider: string;
  valid: boolean;
  has_data: boolean;
  message: string;
  error_code?: string | null;
}

export interface ConnectUrlResponse {
  connect_session_token: string;
  connection_id: string;
}

export type ConnectionStatus =
  | "idle"
  | "connecting"
  | "connected"
  | "error";
