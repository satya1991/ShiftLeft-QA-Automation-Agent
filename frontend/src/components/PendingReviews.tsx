import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type PendingReviewSummary } from "../api/client";
import JiraStatusButton from "./JiraStatusButton";

const GATE_LABELS: Record<string, string> = {
  approval: "QA Approval",
  feature_development: "Feature Development",
  automation_review: "Automation Review",
  bug_fix: "Bug Fix",
};

const GATE_COLORS: Record<string, string> = {
  approval: "bg-amber-100 text-amber-700",
  feature_development: "bg-blue-100 text-blue-700",
  automation_review: "bg-violet-100 text-violet-700",
  bug_fix: "bg-red-100 text-red-700",
};

export default function PendingReviews() {
  const [reviews, setReviews] = useState<PendingReviewSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getPendingReviews()
      .then(setReviews)
      .catch(() => setReviews([]))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-6 min-w-0">
        <h2 className="text-lg font-semibold mb-4">Pending Human Actions</h2>
        <p className="text-sm text-gray-400">Loading...</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-6 min-w-0 max-w-full">
      <h2 className="text-lg font-semibold mb-4">
        Pending Human Actions
        {reviews.length > 0 && (
          <span className="ml-2 text-xs font-normal bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full">
            {reviews.length}
          </span>
        )}
      </h2>

      {reviews.length === 0 ? (
        <p className="text-sm text-gray-400">
          No workflows awaiting human action. Start one above.
        </p>
      ) : (
        <div className="space-y-3 min-w-0">
          {reviews.map((r) => (
            <div
              key={r.thread_id}
              className="p-4 border border-gray-200 rounded-lg hover:border-indigo-300 hover:bg-indigo-50/30 transition-all min-w-0"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 min-w-0">
                <Link to={`/review/${r.thread_id}`} className="min-w-0 flex-1">
                  <span className="font-medium text-sm">
                    {r.jira_key || "Unknown"}
                  </span>
                  <span
                    className={`ml-3 text-xs px-2 py-0.5 rounded-full ${GATE_COLORS[r.gate] || "bg-gray-100 text-gray-600"}`}
                  >
                    {GATE_LABELS[r.gate] || r.status}
                  </span>
                  {r.context_analysis && (
                    <p className="mt-1 text-xs text-gray-500 truncate">
                      {(r.context_analysis as Record<string, string>)
                        .business_objective || ""}
                    </p>
                  )}
                </Link>
                <div
                  className="flex items-center gap-2 shrink-0"
                  onClick={(e) => e.stopPropagation()}
                >
                  <JiraStatusButton threadId={r.thread_id} jiraKey={r.jira_key} />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
