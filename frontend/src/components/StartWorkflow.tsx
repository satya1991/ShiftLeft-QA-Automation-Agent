import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";

export default function StartWorkflow() {
  const navigate = useNavigate();
  const [jiraKey, setJiraKey] = useState("");
  const [projectKey, setProjectKey] = useState("SCRUM");
  const [loading, setLoading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");

  async function handleCreateStory() {
    setCreating(true);
    setError("");
    setInfo("");
    try {
      const created = await api.createJiraStory({
        project_key: projectKey.trim() || "SCRUM",
      });
      setJiraKey(created.key);
      setProjectKey(created.project_key);
      setInfo(
        `Created live Jira story ${created.key}` +
          (created.url ? ` — ${created.url}` : "") +
          ". Review the key, then Generate QA Artifacts."
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create Jira story");
    } finally {
      setCreating(false);
    }
  }

  async function handleStart() {
    if (!jiraKey.trim()) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.startWorkflow(jiraKey.trim(), projectKey.trim());
      navigate(`/review/${res.thread_id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to start workflow");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <h2 className="text-lg font-semibold mb-4">Start New QA Workflow</h2>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm break-words">
          {error}
        </div>
      )}
      {info && (
        <div className="mb-4 p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm break-words">
          {info}
        </div>
      )}

      <div className="flex flex-col gap-3 min-w-0">
        <input
          type="text"
          placeholder="Jira Key (e.g. SCRUM-6)"
          value={jiraKey}
          onChange={(e) => setJiraKey(e.target.value)}
          className="w-full min-w-0 px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none text-sm"
          onKeyDown={(e) => e.key === "Enter" && handleStart()}
        />
        <div className="flex flex-col sm:flex-row gap-3 min-w-0">
          <input
            type="text"
            placeholder="Project Key (e.g. SCRUM)"
            value={projectKey}
            onChange={(e) => setProjectKey(e.target.value)}
            className="w-full sm:w-48 min-w-0 px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none text-sm"
          />
          <button
            type="button"
            onClick={handleCreateStory}
            disabled={creating || loading}
            className="w-full sm:w-auto px-4 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg font-medium text-sm disabled:opacity-50"
          >
            {creating ? "Creating in Jira..." : "Create Login Story in Jira"}
          </button>
          <button
            type="button"
            onClick={handleStart}
            disabled={loading || !jiraKey.trim()}
            className="w-full sm:w-auto px-6 py-2.5 bg-indigo-600 text-white rounded-lg font-medium text-sm hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? "Generating..." : "Generate QA Artifacts"}
          </button>
        </div>
      </div>
      <p className="mt-2 text-xs text-gray-400">
        Live Jira mode: create a Story with login acceptance criteria in project{" "}
        <span className="font-medium text-gray-500">{projectKey || "SCRUM"}</span>, or
        paste an existing key. The Context Agent will ingest the real ticket, then
        Contract / QA Architect run and pause for HITL #1. Stage comments post back to Jira.
      </p>
    </div>
  );
}
