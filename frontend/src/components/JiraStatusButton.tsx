import { useState } from "react";
import { api, type JiraTicketStatus } from "../api/client";

interface Props {
  threadId?: string | null;
  jiraKey?: string | null;
  className?: string;
}

export default function JiraStatusButton({ threadId, jiraKey, className = "" }: Props) {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [ticket, setTicket] = useState<JiraTicketStatus | null>(null);

  async function openModal() {
    if (!threadId && !jiraKey) return;
    setOpen(true);
    setLoading(true);
    setError("");
    setTicket(null);
    try {
      const data = threadId
        ? await api.getWorkflowJiraStatus(threadId)
        : await api.getJiraStatusByKey(jiraKey!);
      setTicket(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load Jira status");
      setTicket(null);
    } finally {
      setLoading(false);
    }
  }

  function openInAtlassian() {
    const url =
      ticket?.url ||
      (ticket?.key || jiraKey
        ? `https://chimeratechnologies-team-e0h3noz1.atlassian.net/browse/${encodeURIComponent(
            (ticket?.key || jiraKey || "").trim()
          )}`
        : null);
    if (!url) return;
    window.open(url, "_blank", "noopener,noreferrer");
  }

  if (!threadId && !jiraKey) return null;

  return (
    <>
      <button
        type="button"
        onClick={openModal}
        className={`inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100 transition-colors shrink-0 ${className}`}
      >
        <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
          <path d="M11.53 2c0 2.4 1.97 4.35 4.35 4.35h1.52v1.5c0 2.4 1.97 4.36 4.35 4.36V2.01C21.74 2 11.53 2 11.53 2zM2 11.55c0 2.4 1.97 4.35 4.35 4.35h1.52v1.5c0 2.4 1.97 4.36 4.35 4.36V11.55H2z" />
        </svg>
        View Jira Ticket
      </button>

      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            className="absolute inset-0 bg-black/40"
            aria-label="Close"
            onClick={() => setOpen(false)}
          />
          <div className="relative w-full max-w-lg max-h-[85dvh] overflow-hidden bg-white rounded-2xl shadow-xl flex flex-col">
            <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100 shrink-0">
              <div>
                <h3 className="text-base font-semibold text-gray-900">Jira Ticket Status</h3>
                <p className="text-[11px] text-gray-400 mt-0.5">
                  Live ticket linked to this workflow
                </p>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="text-gray-400 hover:text-gray-700 text-sm"
              >
                Close
              </button>
            </div>

            <div className="p-4 overflow-y-auto min-h-0 flex-1">
              {loading && <p className="text-sm text-gray-400">Loading from Jira...</p>}
              {error && (
                <p className="text-sm text-red-600 break-words">{error}</p>
              )}
              {ticket && !loading && (
                <div className="space-y-4 min-w-0">
                  {ticket.notice && (
                    <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-900 break-words">
                      {ticket.notice}
                    </div>
                  )}
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-blue-700">{ticket.key}</span>
                      <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 font-medium">
                        {ticket.status}
                      </span>
                      {ticket.priority && (
                        <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">
                          {ticket.priority}
                        </span>
                      )}
                      {ticket.source && (
                        <span
                          className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                            ticket.source === "live"
                              ? "bg-blue-100 text-blue-700"
                              : "bg-gray-100 text-gray-600"
                          }`}
                        >
                          {ticket.source === "live" ? "Live Atlassian" : `Source: ${ticket.source}`}
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-gray-800 mt-2 break-words">{ticket.summary}</p>
                  </div>

                  <dl className="grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <dt className="text-gray-400">Type</dt>
                      <dd className="font-medium text-gray-800">{ticket.issue_type || "—"}</dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Assignee (current stage)</dt>
                      <dd className="font-medium text-indigo-700 break-words">
                        {ticket.assignee || "Unassigned"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Current stage</dt>
                      <dd className="font-medium text-gray-800 break-words">
                        {ticket.current_stage || "—"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Jira board assignee</dt>
                      <dd className="font-medium text-gray-800">
                        {ticket.jira_assignee || "Unassigned"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Reporter</dt>
                      <dd className="font-medium text-gray-800">{ticket.reporter || "—"}</dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Workflow</dt>
                      <dd className="font-medium text-gray-800 break-all">
                        {ticket.workflow_status || "—"}
                      </dd>
                    </div>
                    <div className="col-span-2">
                      <dt className="text-gray-400">Updated</dt>
                      <dd className="font-medium text-gray-800">{ticket.updated || "—"}</dd>
                    </div>
                  </dl>

                  <div>
                    <h4 className="text-sm font-semibold text-gray-900 mb-2">
                      Recent comments (LangGraph stage updates)
                    </h4>
                    {ticket.recent_comments.length === 0 ? (
                      <p className="text-xs text-gray-400">No comments yet.</p>
                    ) : (
                      <ul className="space-y-2 max-h-48 overflow-y-auto">
                        {ticket.recent_comments.map((c, i) => (
                          <li
                            key={i}
                            className="p-2.5 rounded-lg bg-gray-50 border border-gray-100 text-xs min-w-0"
                          >
                            <div className="flex justify-between gap-2 text-gray-400 mb-1">
                              <span className="truncate">{c.author || "Unknown"}</span>
                              <span className="shrink-0">{c.created || ""}</span>
                            </div>
                            <p className="text-gray-700 break-words whitespace-pre-wrap">
                              {c.body || "(empty)"}
                            </p>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="px-4 py-3 border-t border-gray-100 shrink-0 bg-gray-50/80">
              <button
                type="button"
                onClick={openInAtlassian}
                disabled={loading || (!ticket?.url && !ticket?.key && !jiraKey)}
                className="w-full px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                Open in Atlassian
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
