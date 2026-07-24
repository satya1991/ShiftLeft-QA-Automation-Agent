import { useEffect, useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { api, type LifecycleStep, type WorkflowResult } from "../api/client";
import JsonEditor from "../components/JsonEditor";
import JiraStatusButton from "../components/JiraStatusButton";

function artifactForStep(
  result: WorkflowResult,
  key: string
): unknown {
  switch (key) {
    case "context_analysis":
      return result.context_analysis;
    case "locator_contract":
      return result.locator_contract;
    case "bdd_test_cases":
      return result.bdd_test_cases;
    case "test_plan":
      return result.test_plan;
    case "dev_guidelines":
      return result.dev_guidelines;
    case "feature_package":
      return {
        uploaded: result.feature_package_uploaded,
        filename: result.feature_package_name,
        note: "Developer downloaded the guideline package, implemented the feature, and uploaded completed artifacts.",
      };
    case "automation_code":
      return result.automation_code;
    case "validation_report":
      return result.validation_report;
    case "failure_analysis":
      return result.failure_analysis;
    default:
      return null;
  }
}

function LifecycleDrawer({
  step,
  result,
  defaultOpen,
}: {
  step: LifecycleStep;
  result: WorkflowResult;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(Boolean(defaultOpen));
  const artifact = artifactForStep(result, step.artifact_key);
  const done = step.status === "done";

  return (
    <div className="border border-gray-200 rounded-xl overflow-hidden bg-white">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-start gap-3 px-4 py-3 text-left hover:bg-gray-50 transition-colors"
      >
        <span
          className={`mt-0.5 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
            done
              ? "bg-green-100 text-green-700"
              : "bg-gray-100 text-gray-400"
          }`}
        >
          {done ? "✓" : "·"}
        </span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-gray-900">{step.title}</h3>
            <span className="text-xs text-gray-400 shrink-0">
              {open ? "Collapse" : "Expand"}
            </span>
          </div>
          <p className="text-xs text-indigo-600 mt-0.5">{step.role}</p>
          <p className="text-xs text-gray-500 mt-1">{step.summary}</p>
        </div>
      </button>

      {open && (
        <div className="border-t border-gray-100 px-4 py-4 bg-gray-50/60">
          {artifact ? (
            <JsonEditor
              label={`${step.title} — artifact`}
              value={artifact}
              onChange={() => {}}
              readOnly
            />
          ) : (
            <p className="text-sm text-gray-400">No artifact stored for this step.</p>
          )}
        </div>
      )}
    </div>
  );
}

export default function ResultPage() {
  const { threadId } = useParams<{ threadId: string }>();
  const navigate = useNavigate();
  const [result, setResult] = useState<WorkflowResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [expandAll, setExpandAll] = useState(false);
  const [rerouting, setRerouting] = useState(false);

  useEffect(() => {
    if (!threadId) return;
    api
      .getWorkflowResult(threadId)
      .then(setResult)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [threadId]);

  if (loading) {
    return (
      <div className="text-center py-20 text-gray-400">Loading results...</div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-20">
        <p className="text-red-500 mb-4">{error}</p>
        <Link to="/" className="text-sm text-indigo-600 hover:underline">
          Back to Dashboard
        </Link>
      </div>
    );
  }

  if (!result) return null;

  const code = result.automation_code as Record<string, unknown> | null;
  const report = result.validation_report as Record<string, unknown> | null;
  const passed = report?.passed === true;
  const lifecycle = result.lifecycle || [];
  const stateAvailable = result.state_available !== false;
  const title =
    result.status === "COMPLETED"
      ? "Workflow Completed"
      : result.status === "FAILED"
        ? "Workflow Failed"
        : result.status === "AWAITING_BUG_FIX"
          ? "Bug Fix In Progress"
          : stateAvailable
            ? "Workflow Result"
            : "Workflow Record";

  const needsBugFixLoop =
    stateAvailable &&
    Boolean(threadId) &&
    (passed === false ||
      result.status === "FAILED" ||
      result.status === "AWAITING_BUG_FIX" ||
      report?.runtime_passed === false);

  async function handleRerouteToGuidelines() {
    if (!threadId) return;
    setRerouting(true);
    setActionError("");
    try {
      const res = await api.rerouteValidationFailures(threadId);
      navigate(`/review/${res.thread_id}`);
    } catch (err: unknown) {
      setActionError(
        err instanceof Error ? err.message : "Failed to reroute to Developer Guideline"
      );
    } finally {
      setRerouting(false);
    }
  }

  return (
    <div className="space-y-4 min-w-0 max-w-full">
      <div className="flex items-start justify-between gap-3 min-w-0">
        <div className="min-w-0 flex-1">
          <h1 className="text-xl sm:text-2xl font-bold text-gray-900">{title}</h1>
          <p className="text-sm text-gray-500 mt-1 break-words">
            {result.jira_key}
            {result.project_key ? ` (${result.project_key})` : ""}
            {stateAvailable
              ? " — review the full Shift-Left lifecycle below"
              : " — metadata from Postgres (live artifacts unavailable)"}
          </p>
        </div>
        <div className="flex flex-col sm:flex-row items-end sm:items-center gap-2 shrink-0">
          <JiraStatusButton threadId={threadId} jiraKey={result.jira_key} />
          <span
            className={`text-xs px-3 py-1 rounded-full font-medium ${
              result.status === "COMPLETED"
                ? "bg-green-100 text-green-700"
                : result.status === "FAILED"
                  ? "bg-red-100 text-red-700"
                  : "bg-gray-100 text-gray-700"
            }`}
          >
            {result.status}
          </span>
        </div>
      </div>

      {!stateAvailable && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <p className="font-medium mb-1">Live graph state unavailable</p>
          <p className="text-amber-800/90">
            {result.notice ||
              "Artifacts were lost after an API restart. Postgres still stores this run’s status and Jira key."}
          </p>
          <div className="mt-3 flex flex-wrap gap-3">
            <Link to="/" className="text-indigo-700 font-medium hover:underline">
              Back to Dashboard
            </Link>
            <span className="text-amber-700/80 text-xs self-center">
              Thread: {result.thread_id}
            </span>
          </div>
        </div>
      )}

      {report && (
        <div
          className={`rounded-xl shadow-sm border p-6 ${
            passed
              ? "bg-green-50 border-green-200"
              : "bg-red-50 border-red-200"
          }`}
        >
          <h2 className="text-lg font-semibold mb-2">
            Validation: {passed ? "PASSED" : "FAILED"}
          </h2>
          <p className="text-sm break-words">
            {(report.summary as string) || "No summary available."}
          </p>
          <div className="mt-3 flex flex-wrap gap-4 text-xs">
            <span>
              Checks: {String(report.passed_checks)}/{String(report.total_checks)}
            </span>
            <span>Locator Coverage: {String(report.locator_coverage_percent)}%</span>
            <span>BDD Coverage: {String(report.bdd_coverage_percent)}%</span>
          </div>

          {(report.runtime_base_url || report.runtime_summary) && (
            <div className="mt-4 p-4 rounded-lg bg-white/80 border border-emerald-200 space-y-2">
              <h3 className="text-sm font-semibold text-emerald-900">
                Live Playwright against Docker QA
              </h3>
              {report.runtime_base_url ? (
                <p className="text-xs text-gray-700 break-all">
                  Target:{" "}
                  <span className="font-mono text-emerald-800">
                    {String(report.runtime_base_url)}
                  </span>
                </p>
              ) : null}
              <p className="text-xs text-gray-700">
                Runtime:{" "}
                <span
                  className={
                    report.runtime_passed === true
                      ? "text-green-700 font-semibold"
                      : report.runtime_passed === false
                        ? "text-red-700 font-semibold"
                        : "text-gray-600"
                  }
                >
                  {report.runtime_passed === true
                    ? "PASSED"
                    : report.runtime_passed === false
                      ? "FAILED"
                      : "N/A"}
                </span>
                {report.runtime_summary
                  ? ` — ${String(report.runtime_summary)}`
                  : ""}
              </p>
              {Array.isArray(report.runtime_checks) &&
                (report.runtime_checks as Array<Record<string, unknown>>).length >
                  0 && (
                  <ul className="mt-2 max-h-48 overflow-y-auto text-xs space-y-1">
                    {(report.runtime_checks as Array<Record<string, unknown>>).map(
                      (c, i) => (
                        <li
                          key={`${String(c.name)}-${i}`}
                          className="flex gap-2 items-start"
                        >
                          <span
                            className={
                              c.passed
                                ? "text-green-600 font-bold"
                                : "text-red-600 font-bold"
                            }
                          >
                            {c.passed ? "✓" : "✗"}
                          </span>
                          <span className="break-all text-gray-700">
                            {String(c.name)}
                            {c.detail ? ` (${String(c.detail)})` : ""}
                          </span>
                        </li>
                      )
                    )}
                  </ul>
                )}

              {Array.isArray(report.runtime_artifacts) &&
                (report.runtime_artifacts as Array<Record<string, unknown>>).length >
                  0 && (
                  <div className="mt-4 space-y-3">
                    <p className="text-xs font-semibold text-gray-800">
                      Playwright artifacts (auto-captured)
                    </p>
                    <div className="grid gap-3 sm:grid-cols-2">
                      {(
                        report.runtime_artifacts as Array<Record<string, unknown>>
                      )
                        .filter((a) => a.kind === "screenshot" || String(a.name).endsWith(".png"))
                        .map((a, i) => {
                          const name = String(a.name || `shot-${i}.png`);
                          const tid = threadId || result?.thread_id || "";
                          const src = `/api/workflows/${tid}/artifacts/${encodeURIComponent(name)}`;
                          return (
                            <figure
                              key={`${name}-${i}`}
                              className="border border-gray-200 rounded-lg overflow-hidden bg-white"
                            >
                              <img
                                src={src}
                                alt={name}
                                className="w-full max-h-56 object-contain bg-slate-50"
                              />
                              <figcaption className="px-2 py-1.5 text-[11px] text-gray-600 break-all">
                                {name}
                              </figcaption>
                            </figure>
                          );
                        })}
                    </div>
                    <ul className="text-xs text-gray-600 space-y-1">
                      {(
                        report.runtime_artifacts as Array<Record<string, unknown>>
                      )
                        .filter((a) => a.kind === "html" || String(a.name).endsWith(".html"))
                        .map((a, i) => {
                          const name = String(a.name || `page-${i}.html`);
                          const tid = threadId || result?.thread_id || "";
                          return (
                            <li key={`${name}-${i}`}>
                              <a
                                className="text-blue-700 hover:underline"
                                href={`/api/workflows/${tid}/artifacts/${encodeURIComponent(name)}`}
                                target="_blank"
                                rel="noreferrer"
                              >
                                Open {name}
                              </a>
                            </li>
                          );
                        })}
                    </ul>
                  </div>
                )}
            </div>
          )}

          {!report.runtime_base_url && !report.runtime_summary && (
            <p className="mt-3 text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
              No live Playwright run was recorded for this workflow (static code checks
              only). Start a Docker QA environment at HITL #2 before confirming.
            </p>
          )}

          {needsBugFixLoop && (
            <div className="mt-4 flex flex-col sm:flex-row sm:items-center gap-3">
              <button
                type="button"
                onClick={() => void handleRerouteToGuidelines()}
                disabled={rerouting}
                className="px-4 py-2.5 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
              >
                {rerouting
                  ? "Sending to Developer Guideline..."
                  : "Send failures to Developer Guideline"}
              </button>
              <p className="text-xs text-red-800/80">
                Restarts the bug-fix loop: revised guidelines → development team → revalidation
                until checks pass.
              </p>
            </div>
          )}
        </div>
      )}

      {actionError && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm break-words">
          {actionError}
        </div>
      )}

      {error && !result && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm break-words">
          {error}
        </div>
      )}

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-semibold">Lifecycle Review</h2>
            <p className="text-xs text-gray-500 mt-1">
              Expand any step to inspect what happened and the artifacts produced.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setExpandAll((v) => !v)}
            className="text-xs font-medium text-indigo-600 hover:text-indigo-800"
          >
            {expandAll ? "Collapse all" : "Expand all"}
          </button>
        </div>

        <div className="space-y-3" key={expandAll ? "open" : "closed"}>
          {lifecycle.length === 0 ? (
            <p className="text-sm text-gray-400">
              {stateAvailable
                ? "No lifecycle steps recorded for this run."
                : "Lifecycle artifacts are not available for this record."}
            </p>
          ) : (
            lifecycle.map((step, idx) => (
              <LifecycleDrawer
                key={`${step.id}-${expandAll}`}
                step={step}
                result={result}
                defaultOpen={expandAll || idx === lifecycle.length - 1}
              />
            ))
          )}
        </div>

        {result.human_feedback && (
          <div className="mt-4 p-3 bg-amber-50 border border-amber-100 rounded-lg text-sm text-amber-900">
            <span className="font-medium">Latest human feedback: </span>
            {result.human_feedback}
          </div>
        )}
      </div>

      {code && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <h2 className="text-lg font-semibold mb-4">Generated Code Files</h2>

          {(["page_objects", "test_files", "fixtures", "utilities"] as const).map(
            (group) => {
              const files = (code[group] as Array<Record<string, string>>) || [];
              if (files.length === 0) return null;
              return (
                <div key={group} className="mb-6">
                  <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wide mb-2">
                    {group.replace("_", " ")}
                  </h3>
                  {files.map((f, i) => (
                    <details key={i} className="mb-2">
                      <summary className="cursor-pointer text-sm font-medium text-indigo-600 hover:text-indigo-800">
                        {f.file_name}
                      </summary>
                      <pre className="mt-2 p-3 bg-gray-900 text-gray-100 rounded-lg text-xs overflow-x-auto whitespace-pre-wrap">
                        {f.code}
                      </pre>
                    </details>
                  ))}
                </div>
              );
            }
          )}
        </div>
      )}

      <Link
        to="/"
        className="inline-block text-sm text-indigo-600 hover:underline"
      >
        &larr; Back to Dashboard
      </Link>
    </div>
  );
}
