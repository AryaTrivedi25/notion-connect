// frontend/components/DocumentList.tsx

import type { NotionDocument } from "@/lib/types";

interface DocumentListProps {
  documents: NotionDocument[];
  total: number;
  storedInDb: boolean;
}

export function DocumentList({ documents, total, storedInDb }: DocumentListProps) {
  if (documents.length === 0) {
    return (
      <div className="empty-state">
        <p className="empty-icon" aria-hidden="true">📭</p>
        <p className="empty-text">No Notion pages found.</p>
        <p className="empty-sub">
          Make sure your Notion integration has access to at least one page.
        </p>
      </div>
    );
  }

  return (
    <section className="doc-section">
      <header className="doc-header">
        <h2 className="doc-count">
          {total} page{total !== 1 ? "s" : ""} found
        </h2>
        {storedInDb && (
          <span className="db-badge" title="Saved to Supabase">
            💾 Synced
          </span>
        )}
      </header>

      <ul className="doc-list" aria-label="Notion pages">
        {documents.map((doc) => (
          <li key={doc.notion_page_id} className="doc-item">
            <div className="doc-item-inner">
              <span className="doc-icon" aria-hidden="true">📄</span>
              <div className="doc-info">
                <p className="doc-title">{doc.title}</p>
                <p className="doc-id">ID: {doc.notion_page_id}</p>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
