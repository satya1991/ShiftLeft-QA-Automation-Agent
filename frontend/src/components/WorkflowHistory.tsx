import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api, type WorkflowHistoryItem } from "../api/client";
import JiraStatusButton from "./JiraStatusButton";

const HITL_STATUSES = new Set([
  "AWAITING_REVIEW",
  "AWAITING_FEATURE_DEV",
  "AWAITING_AUTOMATION_REVIEW",
  "AWAITING_BUG_FIX",
]);

const STATUS_COLORS: Record<string, string> = {
  COMPLETED: "bg-emerald-100 text-emerald-700",
  FAILED: "bg-red-100 text-red-700",
  AWAITING_REVIEW: "bg-amber-100 text-amber-700",
  AWAITING_FEATURE_DEV: "bg-blue-100 text-blue-700",
  AWAITING_AUTOMATION_REVIEW: "bg-violet-100 text-violet-700",
  AWAITING_BUG_FIX: "bg-red-100 text-red-700",
  REVISING_TESTS: "bg-orange-100 text-orange-700",
  GENERATING_CODE: "bg-sky-100 text-sky-700",
  VALIDATING: "bg-cyan-100 text-cyan-700",
  RUNNING: "bg-slate-100 text-slate-700",
  PENDING: "bg-gray-100 text-gray-600",
  APPROVED: "bg-lime-100 text-lime-700",
};

function formatDate(value: string) {
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

function detailPath(wf: WorkflowHistoryItem): string | null {
  if (!wf.thread_id) return null;
  // Prefer result for terminal / non-interactive statuses. HITL still opens review;
  // ReviewPage redirects to result if LangGraph memory was lost after restart.
  if (HITL_STATUSES.has(wf.status)) return `/review/${wf.thread_id}`;
  return `/result/${wf.thread_id}`;
}

type StatusFilter = "ALL" | "ACTIVE" | "COMPLETED" | "FAILED" | "HITL";

export default function WorkflowHistory() {
  const [workflows, setWorkflows] = useState<WorkflowHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState<StatusFilter>("ALL");

  useEffect(() => {
    api
      .listWorkflows()
      .then(setWorkflows)
      .catch((err: unknown) => {
        setWorkflows([]);
        setError(err instanceof Error ? err.message : "Failed to load workflows");
      })
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    if (filter === "ALL") return workflows;
    if (filter === "COMPLETED") return workflows.filter((w) => w.status === "COMPLETED");
    if (filter === "FAILED") return workflows.filter((w) => w.status === "FAILED");
    if (filter === "HITL") return workflows.filter((w) => HITL_STATUSES.has(w.status));
    return workflows.filter(
      (w) => w.status !== "COMPLETED" && w.status !== "FAILED"
    );
  }, [workflows, filter]);

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-6 min-w-0">
        <h2 className="text-lg font-semibold mb-4">Workflow History</h2>
        <p className="text-sm text-gray-400">Loading...</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-6 min-w-0 max-w-full">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <h2 className="text-lg font-semibold">
          Workflow History
          {workflows.length > 0 && (
            <span className="ml-2 text-xs font-normal bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
              {workflows.length}
            </span>
          )}
        </h2>
        <div className="flex flex-wrap gap-1.5">
          {(
            [
              ["ALL", "All"],
              ["ACTIVE", "In progress"],
              ["HITL", "Awaiting human"],
              ["COMPLETED", "Completed"],
              ["FAILED", "Failed"],
            ] as const
          ).map(([value, label]) => (
            <button
              key={value}
              type="button"
              onClick={() => setFilter(value)}
              className={`text-xs px-2.5 py-1 rounded-md border transition-colors ${
                filter === value
                  ? "bg-indigo-600 text-white border-indigo-600"
                  : "bg-white text-gray-600 border-gray-200 hover:border-indigo-300"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <p className="text-sm text-red-600 mb-3">{error}</p>
      )}

      {filtered.length === 0 ? (
        <p className="text-sm text-gray-400">
          {workflows.length === 0
            ? "No workflows stored yet. Start one above."
            : "No workflows match this filter."}
        </p>
      ) : (
        <div className="overflow-x-auto -mx-1">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-gray-500 border-b border-gray-200">
                <th className="py-2 px-2 font-medium">Jira</th>
                <th className="py-2 px-2 font-medium">Status</th>
                <th className="py-2 px-2 font-medium hidden sm:table-cell">Updated</th>
                <th className="py-2 px-2 font-medium hidden md:table-cell">Created</th>
                <th className="py-2 px-2 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((wf) => {
                const path = detailPath(wf);
                return (
                  <tr
                    key={wf.id}
                    className="border-b border-gray-100 last:border-0 hover:bg-gray-50/80"
                  >
                    <td className="py-3 px-2 align-top">
                      <div className="font-medium text-gray-900">
                        {wf.jira_key || "—"}
                      </div>
                      <div className="text-xs text-gray-400 truncate max-w-[14rem]">
                        {wf.workflow_name}
                      </div>
                    </td>
                    <td className="py-3 px-2 align-top">
                      <span
                        className={`inline-block text-xs px-2 py-0.5 rounded-full whitespace-nowrap ${
                          STATUS_COLORS[wf.status] || "bg-gray-100 text-gray-600"
                        }`}
                      >
                        {wf.status}
                      </span>
                    </td>
                    <td className="py-3 px-2 align-top text-gray-500 whitespace-nowrap hidden sm:table-cell">
                      {formatDate(wf.updated_at)}
                    </td>
                    <td className="py-3 px-2 align-top text-gray-500 whitespace-nowrap hidden md:table-cell">
                      {formatDate(wf.created_at)}
                    </td>
                    <td className="py-3 px-2 align-top">
                      <div className="flex flex-wrap items-center justify-end gap-2">
                        {path && (
                          <Link
                            to={path}
                            className="text-xs font-medium text-indigo-600 hover:text-indigo-800"
                          >
                            {HITL_STATUSES.has(wf.status) ? "Open review" : "View result"}
                          </Link>
                        )}
                        <JiraStatusButton
                          threadId={wf.thread_id}
                          jiraKey={wf.jira_key}
                        />
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
