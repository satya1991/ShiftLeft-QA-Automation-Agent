import { useEffect, useState, type ReactNode } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api, type PendingReviewDetail } from "../api/client";
import JsonEditor from "../components/JsonEditor";
import JiraStatusButton from "../components/JiraStatusButton";

const WAITING_STATUSES = new Set([
  "AWAITING_FEATURE_DEV",
  "AWAITING_BUG_FIX",
  "AWAITING_REVIEW",
  "AWAITING_AUTOMATION_REVIEW",
]);

function ArtifactPanel({
  title,
  children,
  defaultOpen = false,
  badge,
}: {
  title: string;
  children: ReactNode;
  defaultOpen?: boolean;
  badge?: string;
}) {
  return (
    <details
      open={defaultOpen}
      className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-visible group"
    >
      <summary className="cursor-pointer list-none px-4 py-3 flex items-center justify-between gap-3 hover:bg-gray-50">
        <h2 className="text-base font-semibold text-gray-900 flex items-center gap-2 min-w-0">
          <span className="truncate">{title}</span>
          {badge && (
            <span className="text-xs font-normal text-indigo-500 shrink-0">{badge}</span>
          )}
        </h2>
        <span className="text-xs text-gray-400 shrink-0 group-open:hidden">Expand</span>
        <span className="text-xs text-gray-400 shrink-0 hidden group-open:inline">Collapse</span>
      </summary>
      <div className="px-4 pb-4 border-t border-gray-100 pt-3 min-w-0">{children}</div>
    </details>
  );
}

export default function ReviewPage() {
  const { threadId } = useParams<{ threadId: string }>();
  const navigate = useNavigate();

  const [detail, setDetail] = useState<PendingReviewDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [actionMode, setActionMode] = useState<"approve" | "changes" | null>(null);
  const [uploading, setUploading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");

  const [editedContract, setEditedContract] = useState<unknown>(null);
  const [editedBDD, setEditedBDD] = useState<unknown>(null);
  const [editedAutomation, setEditedAutomation] = useState<unknown>(null);
  const [feedback, setFeedback] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dockerImage, setDockerImage] = useState("");
  const [externalUrl, setExternalUrl] = useState("");
  const [startingQa, setStartingQa] = useState(false);

  useEffect(() => {
    if (!threadId) return;
    let cancelled = false;
    api
      .getReviewDetail(threadId)
      .then((d) => {
        if (cancelled) return;
        setDetail(d);
        setEditedContract(d.locator_contract);
        setEditedBDD(d.bdd_test_cases);
        setEditedAutomation(d.automation_code);
      })
      .catch(async (e: unknown) => {
        const message = e instanceof Error ? e.message : String(e);
        // Graph state is gone after API restart — fall back to result/metadata view.
        if (message.includes("404") || message.toLowerCase().includes("not found")) {
          try {
            await api.getWorkflowResult(threadId);
            if (!cancelled) navigate(`/result/${threadId}`, { replace: true });
            return;
          } catch {
            /* show original error below */
          }
        }
        if (!cancelled) setError(message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [threadId, navigate]);

  async function refreshDetail(id: string) {
    const refreshed = await api.getReviewDetail(id);
    setDetail(refreshed);
    setEditedContract(refreshed.locator_contract);
    setEditedBDD(refreshed.bdd_test_cases);
    setEditedAutomation(refreshed.automation_code);
    setFeedback("");
    setSelectedFile(null);
  }

  async function handleDownloadPackage() {
    if (!threadId) return;
    setDownloading(true);
    setError("");
    try {
      await api.downloadDevPackage(threadId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Download failed");
    } finally {
      setDownloading(false);
    }
  }

  async function handleUploadPackage() {
    if (!threadId || !selectedFile) return;
    setUploading(true);
    setError("");
    try {
      await api.uploadFeaturePackage(threadId, selectedFile);
      await refreshDetail(threadId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function handleStartDemoQa() {
    if (!threadId) return;
    setStartingQa(true);
    setError("");
    try {
      await api.registerQaEnvironment(threadId, { use_demo_image: true });
      await refreshDetail(threadId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to start demo QA Docker env");
    } finally {
      setStartingQa(false);
    }
  }

  async function handleStartCustomQa() {
    if (!threadId) return;
    setStartingQa(true);
    setError("");
    try {
      if (externalUrl.trim()) {
        await api.registerQaEnvironment(threadId, {
          qa_base_url: externalUrl.trim(),
        });
      } else if (dockerImage.trim()) {
        await api.registerQaEnvironment(threadId, {
          docker_image: dockerImage.trim(),
        });
      } else {
        setError("Provide a Docker image tag or an external QA URL.");
        return;
      }
      await refreshDetail(threadId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to register QA environment");
    } finally {
      setStartingQa(false);
    }
  }

  async function handleRequestChanges() {
    if (!threadId || !detail) return;
    const instructions = feedback.trim();
    if (!instructions) {
      setError("Add instructions describing what the QA agent should change.");
      return;
    }
    setSubmitting(true);
    setActionMode("changes");
    setError("");
    try {
      const res = await api.requestReviewChanges(threadId, instructions);
      if (WAITING_STATUSES.has(res.status)) {
        await refreshDetail(res.thread_id);
      } else {
        navigate(`/result/${res.thread_id}`);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Request changes failed");
    } finally {
      setSubmitting(false);
      setActionMode(null);
    }
  }

  async function handleAction() {
    if (!threadId || !detail) return;
    setSubmitting(true);
    setActionMode("approve");
    setError("");
    try {
      let res: { thread_id: string; status: string };

      if (detail.gate === "approval") {
        res = await api.approveReview(threadId, {
          locator_contract: editedContract as Record<string, unknown>,
          bdd_test_cases: editedBDD as Record<string, unknown>[],
          feedback,
        });
      } else if (detail.gate === "feature_development") {
        res = await api.confirmFeatureDev(threadId, feedback);
      } else if (detail.gate === "automation_review") {
        res = await api.approveAutomation(threadId, {
          feedback,
          automation_code: editedAutomation as Record<string, unknown>,
        });
      } else if (detail.gate === "bug_fix") {
        res = await api.confirmBugFix(threadId, feedback);
      } else {
        throw new Error(`Unknown gate: ${detail.gate}`);
      }

      if (WAITING_STATUSES.has(res.status)) {
        await refreshDetail(res.thread_id);
      } else {
        navigate(`/result/${res.thread_id}`);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setSubmitting(false);
      setActionMode(null);
    }
  }

  if (loading) {
    return (
      <div className="text-center py-20 text-gray-400">
        Loading...
      </div>
    );
  }

  if (error && !detail) {
    return (
      <div className="text-center py-20">
        <p className="text-red-500 mb-4">{error}</p>
        <button
          onClick={() => navigate("/")}
          className="text-sm text-indigo-600 hover:underline"
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  if (!detail) return null;

  const isApproval = detail.gate === "approval";
  const isFeatureDev = detail.gate === "feature_development";
  const isAutomationReview = detail.gate === "automation_review";
  const isBugFix = detail.gate === "bug_fix";

  const title = isApproval
    ? "QA / Product Approval"
    : isFeatureDev
      ? "Feature Development Gate"
      : isAutomationReview
        ? "Automation Lead / SDET Review"
        : "Bug Fix Gate";

  const subtitle = isApproval
    ? "Approve to send artifacts to the Developer Guideline agent, or request changes so the QA Test Architect rewrites the test cases."
    : isFeatureDev
      ? "Download the package, start a Docker QA environment (or external URL), then continue to Automation Coding."
      : isAutomationReview
        ? "Review generated Playwright automation before validation runs against the QA environment."
        : "Developer: download the revised guidelines, fix the app, upload the fixed package (and/or refresh QA URL), then confirm to continue Automation → Validation.";

  const actionLabel = isApproval
    ? actionMode === "approve"
      ? "Generating Developer Guidelines..."
      : "Approve & Continue"
    : isFeatureDev
      ? submitting
        ? "Starting Automation Coding..."
        : "Feature Complete — Generate Automation"
      : isAutomationReview
        ? submitting
          ? "Running Validation..."
          : "Approve Automation — Validate"
        : submitting
          ? "Continuing bug-fix loop..."
          : "Upload complete — Continue to Automation";

  const canConfirmFeature =
    !isFeatureDev ||
    Boolean(detail.feature_package_uploaded) ||
    Boolean(detail.qa_env_ready);

  const canConfirmBugFix =
    !isBugFix ||
    Boolean(detail.feature_package_uploaded) ||
    Boolean(detail.qa_env_ready);

  const canConfirm = canConfirmFeature && canConfirmBugFix;

  return (
    <div className="space-y-4 min-w-0 max-w-full">
      <div className="flex items-start justify-between gap-3 min-w-0">
        <div className="min-w-0 flex-1">
          <h1 className="text-xl sm:text-2xl font-bold text-gray-900 leading-tight">{title}</h1>
          <p className="text-sm text-gray-500 mt-1 break-words">
            {detail.jira_key} &mdash; {subtitle}
          </p>
        </div>
        <div className="flex flex-col sm:flex-row items-end sm:items-center gap-2 shrink-0">
          <JiraStatusButton threadId={threadId} jiraKey={detail.jira_key} />
          <span className="text-xs px-3 py-1 bg-amber-100 text-amber-700 rounded-full font-medium">
            {detail.status}
          </span>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm break-words">
          {error}
        </div>
      )}

      {detail.context_analysis && (
        <ArtifactPanel title="Context Analysis">
          <JsonEditor
            label="Business context produced by the Context Agent"
            value={detail.context_analysis}
            onChange={() => {}}
            readOnly
          />
        </ArtifactPanel>
      )}

      {detail.locator_contract && (
        <ArtifactPanel
          title="Locator Contract"
          defaultOpen={isApproval}
          badge={isApproval ? "(editable)" : undefined}
        >
          <JsonEditor
            label="data-testid Contract"
            value={isApproval ? editedContract : detail.locator_contract}
            onChange={isApproval ? setEditedContract : () => {}}
            readOnly={!isApproval}
          />
        </ArtifactPanel>
      )}

      {(detail.bdd_test_cases?.length > 0 || isApproval) && (
        <ArtifactPanel
          title="BDD Test Cases"
          defaultOpen={isApproval}
          badge={isApproval ? "(editable)" : undefined}
        >
          <JsonEditor
            label="BDD Scenarios"
            value={isApproval ? editedBDD : detail.bdd_test_cases}
            onChange={isApproval ? setEditedBDD : () => {}}
            readOnly={!isApproval}
          />
        </ArtifactPanel>
      )}

      {detail.test_plan && (
        <ArtifactPanel title="Test Plan">
          <JsonEditor
            label="Smoke / regression plan, page objects, fixtures"
            value={detail.test_plan}
            onChange={() => {}}
            readOnly
          />
        </ArtifactPanel>
      )}

      {detail.dev_guidelines && (
        <ArtifactPanel title="Developer Guidelines" defaultOpen={isFeatureDev}>
          <JsonEditor
            label="API contracts, data-testid requirements, coding standards"
            value={detail.dev_guidelines}
            onChange={() => {}}
            readOnly
          />
        </ArtifactPanel>
      )}

      {isFeatureDev && (
        <div className="bg-white rounded-xl shadow-sm border border-blue-200 p-4 sm:p-5 space-y-4">
          <h2 className="text-base font-semibold">Developer Package Handoff</h2>
          <p className="text-sm text-gray-600">
            Download guidelines, then provide a <strong>runnable QA environment</strong>{" "}
            (Docker image or URL). Playwright validation will execute against that target.
          </p>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={handleDownloadPackage}
              disabled={downloading}
              className="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {downloading ? "Preparing ZIP..." : "Download Dev Package (ZIP)"}
            </button>
          </div>

          <div className="border-t border-gray-100 pt-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-800">QA Environment (Docker)</h3>
            <p className="text-xs text-gray-500">
              Preferred path: start the demo login container, or point at your own image / URL.
            </p>
            <button
              type="button"
              onClick={handleStartDemoQa}
              disabled={startingQa}
              className="px-4 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {startingQa ? "Starting container..." : "Start Demo Docker QA (login app)"}
            </button>
            <div className="grid gap-2 sm:grid-cols-2">
              <input
                type="text"
                placeholder="Docker image (e.g. myorg/login:qa)"
                value={dockerImage}
                onChange={(e) => setDockerImage(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <input
                type="text"
                placeholder="Or external QA URL (http://...)"
                value={externalUrl}
                onChange={(e) => setExternalUrl(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <button
              type="button"
              onClick={handleStartCustomQa}
              disabled={startingQa || (!dockerImage.trim() && !externalUrl.trim())}
              className="px-4 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {startingQa ? "Registering..." : "Register QA Environment"}
            </button>
            {detail.qa_env_ready ? (
              <p className="text-sm text-green-700 break-all">
                QA ready ({detail.qa_env_source}): {detail.qa_base_url}
                {detail.qa_docker_image ? ` — image ${detail.qa_docker_image}` : ""}
              </p>
            ) : (
              <p className="text-sm text-amber-700">
                Start a Docker QA env (or upload a package) before confirming.
              </p>
            )}
          </div>

          <div className="border-t border-gray-100 pt-4 space-y-3">
            <label className="block text-sm font-medium text-gray-700">
              Or upload a runnable feature package (ZIP)
            </label>
            <p className="text-xs text-gray-500">
              Supported: static HTML, Node (package.json), Python (app.py/main.py), or Dockerfile.
              Validation will run Playwright against the started app — same as Docker/URL.
            </p>
            <input
              type="file"
              accept=".zip,.html,.htm"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="block w-full max-w-full text-sm text-gray-600 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
            />
            <button
              type="button"
              onClick={handleUploadPackage}
              disabled={!selectedFile || uploading}
              className="px-4 py-2.5 bg-slate-600 hover:bg-slate-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {uploading ? "Uploading & starting QA..." : "Upload Feature Package"}
            </button>
            {detail.feature_package_uploaded && (
              <p className="text-sm text-green-700 break-all">
                Uploaded: {detail.feature_package_name || "feature package"}
                {detail.qa_env_ready && detail.qa_env_source?.startsWith("upload")
                  ? ` — QA ready (${detail.qa_env_source}): ${detail.qa_base_url}`
                  : ""}
              </p>
            )}
          </div>
        </div>
      )}

      {detail.automation_code && (
        <ArtifactPanel
          title="Generated Automation Code"
          defaultOpen={isAutomationReview}
          badge={isAutomationReview ? "(editable)" : undefined}
        >
          <JsonEditor
            label="Playwright tests, page objects, fixtures"
            value={isAutomationReview ? editedAutomation : detail.automation_code}
            onChange={isAutomationReview ? setEditedAutomation : () => {}}
            readOnly={!isAutomationReview}
          />
        </ArtifactPanel>
      )}

      {isBugFix &&
        Array.isArray(
          (detail.validation_report as Record<string, unknown> | null | undefined)
            ?.runtime_artifacts
        ) &&
        (
          (detail.validation_report as Record<string, unknown>)
            .runtime_artifacts as Array<Record<string, unknown>>
        ).length > 0 && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-5 space-y-3">
            <div>
              <h2 className="text-base font-semibold text-gray-900">
                Playwright evidence
              </h2>
              <p className="text-xs text-gray-500 mt-1">
                Auto-captured during Validation — use the page scrollbar (right side of the
                content area) to see all screenshots. Click an image to open full size.
              </p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {(
                (detail.validation_report as Record<string, unknown>)
                  .runtime_artifacts as Array<Record<string, unknown>>
              )
                .filter(
                  (a) =>
                    a.kind === "screenshot" || String(a.name).endsWith(".png")
                )
                .map((a, i) => {
                  const name = String(a.name || `shot-${i}.png`);
                  const src = `/api/workflows/${threadId}/artifacts/${encodeURIComponent(name)}`;
                  return (
                    <figure
                      key={`${name}-${i}`}
                      className="border border-gray-200 rounded-lg overflow-hidden bg-white"
                    >
                      <a href={src} target="_blank" rel="noreferrer">
                        <img
                          src={src}
                          alt={name}
                          className="w-full max-h-64 object-contain bg-slate-50"
                        />
                      </a>
                      <figcaption className="px-2 py-1.5 text-[11px] text-gray-600 break-all">
                        {name}
                      </figcaption>
                    </figure>
                  );
                })}
            </div>
            <ul className="text-xs text-gray-600 space-y-1">
              {(
                (detail.validation_report as Record<string, unknown>)
                  .runtime_artifacts as Array<Record<string, unknown>>
              )
                .filter(
                  (a) => a.kind === "html" || String(a.name).endsWith(".html")
                )
                .map((a, i) => {
                  const name = String(a.name || `page-${i}.html`);
                  return (
                    <li key={`${name}-${i}`}>
                      <a
                        className="text-blue-700 hover:underline"
                        href={`/api/workflows/${threadId}/artifacts/${encodeURIComponent(name)}`}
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

      {detail.failure_analysis && isBugFix && (
        <ArtifactPanel title="Failure Analysis" defaultOpen={false}>
          <JsonEditor
            label="Root causes and suggested fixes"
            value={detail.failure_analysis}
            onChange={() => {}}
            readOnly
          />
        </ArtifactPanel>
      )}

      {isBugFix && detail.dev_guidelines && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-5 space-y-4">
          <div>
            <h2 className="text-base font-semibold">Bug-fix handoff</h2>
            <p className="text-sm text-gray-500 mt-1">
              Same flow as Feature Development: download the package (includes
              <span className="font-medium text-gray-700"> tested_source/</span> from the
              last upload, failure analysis, and revised guidelines), fix the product,
              upload the fixed package (and/or refresh the QA environment), then continue.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={handleDownloadPackage}
              disabled={downloading}
              className="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {downloading ? "Preparing ZIP..." : "Download Bug-Fix Dev Package (ZIP)"}
            </button>
          </div>

          <div className="border-t border-gray-100 pt-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-800">QA Environment (optional refresh)</h3>
            <p className="text-xs text-gray-500">
              If the fixed UI is served from Docker / an external URL, register it again so
              validation hits the updated app.
            </p>
            <button
              type="button"
              onClick={handleStartDemoQa}
              disabled={startingQa}
              className="px-4 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {startingQa ? "Starting container..." : "Start Demo Docker QA (login app)"}
            </button>
            <div className="grid gap-2 sm:grid-cols-2">
              <input
                type="text"
                placeholder="Docker image (e.g. myorg/login:qa)"
                value={dockerImage}
                onChange={(e) => setDockerImage(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <input
                type="text"
                placeholder="Or external QA URL (http://...)"
                value={externalUrl}
                onChange={(e) => setExternalUrl(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <button
              type="button"
              onClick={handleStartCustomQa}
              disabled={startingQa || (!dockerImage.trim() && !externalUrl.trim())}
              className="px-4 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {startingQa ? "Registering..." : "Register QA Environment"}
            </button>
            {detail.qa_env_ready ? (
              <p className="text-sm text-green-700 break-all">
                QA ready ({detail.qa_env_source}): {detail.qa_base_url}
                {detail.qa_docker_image ? ` — image ${detail.qa_docker_image}` : ""}
              </p>
            ) : (
              <p className="text-sm text-amber-700">
                Register a QA env and/or upload the fixed package before continuing.
              </p>
            )}
          </div>

          <div className="border-t border-gray-100 pt-4 space-y-3">
            <label className="block text-sm font-medium text-gray-700">
              Upload fixed feature package (ZIP)
            </label>
            <p className="text-xs text-gray-500">
              Supported: static HTML, Node, Python, or Dockerfile. Playwright validates the started app.
            </p>
            <input
              type="file"
              accept=".zip,.html,.htm"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="block w-full max-w-full text-sm text-gray-600 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
            />
            <button
              type="button"
              onClick={handleUploadPackage}
              disabled={!selectedFile || uploading}
              className="px-4 py-2.5 bg-slate-600 hover:bg-slate-700 text-white rounded-lg text-sm font-semibold disabled:opacity-50"
            >
              {uploading ? "Uploading & starting QA..." : "Upload Fixed Package"}
            </button>
            {detail.feature_package_uploaded && (
              <p className="text-sm text-green-700 break-all">
                Uploaded: {detail.feature_package_name || "fixed package"}
                {detail.qa_env_ready && detail.qa_env_source?.startsWith("upload")
                  ? ` — QA ready (${detail.qa_env_source}): ${detail.qa_base_url}`
                  : ""}
              </p>
            )}
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 sm:p-5">
        <h2 className="text-base font-semibold mb-3">
          {isApproval
            ? "Feedback & Decision"
            : isFeatureDev
              ? "Confirm Feature Development"
              : isAutomationReview
                ? "Approve Automation Code"
                : "Confirm Bug Fix (after upload)"}
        </h2>
        {isBugFix && (
          <p className="text-xs text-gray-500 mb-3">
            Continue stays disabled until a fixed package is uploaded or a QA environment is
            registered — same rule as Feature Development.
          </p>
        )}
        {isApproval && detail.human_feedback && (
          <div className="mb-3 p-3 rounded-lg bg-amber-50 border border-amber-200 text-sm text-amber-900 break-words">
            <span className="font-medium">Last revision request: </span>
            {detail.human_feedback}
          </div>
        )}
        <textarea
          placeholder={
            isApproval
              ? "Required for Request Changes — describe what to rewrite. Optional for Approve."
              : isFeatureDev
                ? "Notes about the feature implementation (optional)..."
                : isAutomationReview
                  ? "Notes about the automation review (optional)..."
                  : "Notes about the bug fix (optional)..."
          }
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
          rows={3}
          className="w-full max-w-full p-3 border border-gray-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 resize-y mb-4"
        />
        <div className="flex flex-col sm:flex-row gap-3">
          {isApproval && (
            <button
              type="button"
              onClick={handleRequestChanges}
              disabled={submitting || !feedback.trim()}
              className="w-full sm:w-auto px-6 py-2.5 bg-amber-600 hover:bg-amber-700 text-white rounded-lg font-semibold text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {actionMode === "changes" ? "Rewriting test cases..." : "Request Changes"}
            </button>
          )}
          <button
            type="button"
            onClick={handleAction}
            disabled={submitting || !canConfirm}
            className={`w-full sm:w-auto px-6 py-2.5 text-white rounded-lg font-semibold text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-colors ${
              isBugFix
                ? "bg-red-600 hover:bg-red-700"
                : isFeatureDev
                  ? "bg-blue-600 hover:bg-blue-700"
                  : isAutomationReview
                    ? "bg-violet-600 hover:bg-violet-700"
                    : "bg-green-600 hover:bg-green-700"
            }`}
          >
            {actionLabel}
          </button>
          {isBugFix && !canConfirmBugFix && (
            <p className="text-xs text-amber-700 self-center">
              Upload the fixed package or register a QA environment before continuing.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
