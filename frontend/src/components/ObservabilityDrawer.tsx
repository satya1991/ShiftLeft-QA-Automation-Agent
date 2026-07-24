import { useCallback, useEffect, useState } from "react";
import {
  api,
  type ObservabilityMetrics,
  type ObservabilityRunMetric,
} from "../api/client";

function formatMs(ms: number | null | undefined) {
  if (ms == null) return "—";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toFixed(1)} s`;
}

function formatTime(value: string | null | undefined) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

function statusClass(status: string | null | undefined, hasError: boolean) {
  const s = (status || "").toLowerCase();
  if (hasError || s === "error" || s === "failed") {
    return "bg-red-100 text-red-700";
  }
  if (s === "success" || s === "completed") {
    return "bg-emerald-100 text-emerald-700";
  }
  return "bg-slate-100 text-slate-700";
}

function StatCard({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 min-w-0">
      <p className="text-[11px] uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-0.5 text-sm font-semibold text-gray-900 truncate">{value}</p>
    </div>
  );
}

function RunRow({ run }: { run: ObservabilityRunMetric }) {
  return (
    <div className="rounded-lg border border-gray-200 p-3 hover:border-indigo-200 hover:bg-indigo-50/30 transition-colors">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-sm font-medium text-gray-900 truncate">
            {run.name || "Untitled run"}
          </p>
          <p className="text-xs text-gray-500 mt-0.5">
            {run.run_type || "run"} · {formatTime(run.start_time)}
          </p>
        </div>
        <span
          className={`shrink-0 text-[11px] px-2 py-0.5 rounded-full font-medium ${statusClass(
            run.status,
            Boolean(run.error)
          )}`}
        >
          {run.error ? "error" : run.status || "unknown"}
        </span>
      </div>
      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-gray-600">
        <span>Latency: {formatMs(run.latency_ms)}</span>
        <span>Tokens: {run.total_tokens ?? "—"}</span>
        {run.total_cost != null && <span>Cost: ${run.total_cost.toFixed(4)}</span>}
      </div>
      {run.error && (
        <p className="mt-2 text-xs text-red-600 break-words line-clamp-3">{run.error}</p>
      )}
      {run.trace_url && (
        <a
          href={run.trace_url}
          target="_blank"
          rel="noreferrer"
          className="mt-2 inline-block text-xs font-medium text-indigo-600 hover:text-indigo-800"
        >
          Open in LangSmith →
        </a>
      )}
    </div>
  );
}

export default function ObservabilityDrawer() {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [metrics, setMetrics] = useState<ObservabilityMetrics | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getObservabilityMetrics(25);
      setMetrics(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load metrics");
      setMetrics(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!open) return;
    void load();
    const id = window.setInterval(() => {
      void load();
    }, 15000);
    return () => window.clearInterval(id);
  }, [open, load]);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="text-sm font-medium text-gray-500 hover:text-indigo-600 transition-colors"
        title="LangSmith observability"
      >
        Observability
      </button>

      {open && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <button
            type="button"
            aria-label="Close observability drawer"
            className="absolute inset-0 bg-black/30"
            onClick={() => setOpen(false)}
          />
          <aside className="relative h-full w-full max-w-md bg-white shadow-xl border-l border-gray-200 flex flex-col animate-in slide-in-from-right">
            <div className="flex items-start justify-between gap-3 px-4 py-3 border-b border-gray-200 shrink-0">
              <div className="min-w-0">
                <h2 className="text-base font-semibold text-gray-900">Observability</h2>
                <p className="text-xs text-gray-500 mt-0.5 truncate">
                  LangSmith · {metrics?.project || "shift-left-qa-platform"}
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => void load()}
                  disabled={loading}
                  className="text-xs px-2.5 py-1 rounded-md border border-gray-200 text-gray-600 hover:border-indigo-300 disabled:opacity-50"
                >
                  {loading ? "Refreshing…" : "Refresh"}
                </button>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  className="text-gray-400 hover:text-gray-700 text-lg leading-none px-1"
                  aria-label="Close"
                >
                  ×
                </button>
              </div>
            </div>

            <div className="flex-1 min-h-0 overflow-y-auto px-4 py-4 space-y-4">
              {error && (
                <p className="text-sm text-red-600 break-words">{error}</p>
              )}

              {metrics && (
                <>
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                        metrics.enabled
                          ? "bg-emerald-100 text-emerald-700"
                          : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      Tracing {metrics.enabled ? "ON" : "OFF"}
                    </span>
                    {metrics.langsmith_url && (
                      <a
                        href={metrics.langsmith_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs font-medium text-indigo-600 hover:underline"
                      >
                        Open project
                      </a>
                    )}
                  </div>

                  {metrics.notice && (
                    <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
                      {metrics.notice}
                    </p>
                  )}

                  <div className="grid grid-cols-2 gap-2">
                    <StatCard label="Runs" value={String(metrics.run_count)} />
                    <StatCard label="Errors" value={String(metrics.error_count)} />
                    <StatCard
                      label="Avg latency"
                      value={formatMs(metrics.avg_latency_ms)}
                    />
                    <StatCard
                      label="Tokens"
                      value={String(metrics.total_tokens || 0)}
                    />
                  </div>

                  <div>
                    <h3 className="text-sm font-semibold text-gray-900 mb-2">
                      Recent traces
                    </h3>
                    {metrics.runs.length === 0 ? (
                      <p className="text-sm text-gray-400">
                        No runs yet. Start a workflow to populate traces.
                      </p>
                    ) : (
                      <div className="space-y-2">
                        {metrics.runs.map((run) => (
                          <RunRow key={run.id} run={run} />
                        ))}
                      </div>
                    )}
                  </div>
                </>
              )}

              {!metrics && !error && loading && (
                <p className="text-sm text-gray-400">Loading LangSmith metrics…</p>
              )}
            </div>
          </aside>
        </div>
      )}
    </>
  );
}
