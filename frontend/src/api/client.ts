const BASE = "";

async function request<T>(
  url: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return res.json();
}

export interface WorkflowStartResponse {
  thread_id: string;
  workflow_id: number | null;
  jira_key: string;
  status: string;
}

export interface PendingReviewSummary {
  thread_id: string;
  jira_key: string | null;
  status: string;
  gate: "approval" | "feature_development" | "automation_review" | "bug_fix" | string;
  context_analysis: Record<string, unknown> | null;
  created_at: string | null;
}

export interface PendingReviewDetail {
  thread_id: string;
  jira_key: string | null;
  project_key: string | null;
  status: string;
  gate: "approval" | "feature_development" | "automation_review" | "bug_fix" | string;
  context_analysis: Record<string, unknown> | null;
  locator_contract: Record<string, unknown> | null;
  bdd_test_cases: Record<string, unknown>[];
  test_plan: Record<string, unknown> | null;
  dev_guidelines: Record<string, unknown> | null;
  automation_code: Record<string, unknown> | null;
  feature_package_uploaded: boolean;
  feature_package_name: string | null;
  failure_analysis: Record<string, unknown> | null;
  human_feedback?: string | null;
  qa_env_ready?: boolean;
  qa_base_url?: string | null;
  qa_docker_image?: string | null;
  qa_env_source?: string | null;
}

export interface LifecycleStep {
  id: string;
  title: string;
  role: string;
  summary: string;
  status: "done" | "pending" | string;
  artifact_key: string;
}

export interface WorkflowResult {
  thread_id: string;
  jira_key: string | null;
  project_key?: string | null;
  status: string;
  context_analysis?: Record<string, unknown> | null;
  locator_contract?: Record<string, unknown> | null;
  bdd_test_cases?: Record<string, unknown>[];
  test_plan?: Record<string, unknown> | null;
  dev_guidelines: Record<string, unknown> | null;
  feature_package_uploaded?: boolean;
  feature_package_name?: string | null;
  human_feedback?: string | null;
  automation_code: Record<string, unknown> | null;
  validation_report: Record<string, unknown> | null;
  failure_analysis: Record<string, unknown> | null;
  lifecycle?: LifecycleStep[];
}

export interface JiraTicketStatus {
  key: string;
  summary: string;
  status: string;
  priority: string | null;
  issue_type: string | null;
  assignee: string | null;
  reporter: string | null;
  updated: string | null;
  url: string | null;
  workflow_status: string | null;
  recent_comments: Array<{
    author: string | null;
    body: string;
    created: string | null;
  }>;
  source?: "live" | "mock" | string;
  notice?: string | null;
}

export const api = {
  startWorkflow(jiraKey: string, projectKey = "", userPrompt = "") {
    return request<WorkflowStartResponse>("/api/workflows/start", {
      method: "POST",
      body: JSON.stringify({
        jira_key: jiraKey,
        project_key: projectKey,
        user_prompt: userPrompt,
      }),
    });
  },

  createJiraStory(payload?: {
    project_key?: string;
    summary?: string;
    description?: string;
  }) {
    return request<{
      key: string;
      id: string | null;
      url: string | null;
      project_key: string;
      summary: string;
    }>("/jira/stories", {
      method: "POST",
      body: JSON.stringify(payload || {}),
    });
  },

  getPendingReviews() {
    return request<PendingReviewSummary[]>("/api/pending-reviews");
  },

  getReviewDetail(threadId: string) {
    return request<PendingReviewDetail>(`/api/pending-reviews/${threadId}`);
  },

  approveReview(
    threadId: string,
    payload: {
      locator_contract?: Record<string, unknown> | null;
      bdd_test_cases?: Record<string, unknown>[] | null;
      feedback?: string;
    }
  ) {
    return request<{ thread_id: string; status: string }>(
      `/api/approve-review/${threadId}`,
      { method: "POST", body: JSON.stringify(payload) }
    );
  },

  requestReviewChanges(threadId: string, feedback: string) {
    return request<{ thread_id: string; status: string }>(
      `/api/request-review-changes/${threadId}`,
      { method: "POST", body: JSON.stringify({ feedback }) }
    );
  },

  downloadDevPackage(threadId: string) {
    return fetch(`${BASE}/api/workflows/${threadId}/dev-package`).then(async (res) => {
      if (!res.ok) {
        const body = await res.text();
        throw new Error(`${res.status}: ${body}`);
      }
      const blob = await res.blob();
      const disposition = res.headers.get("Content-Disposition") || "";
      const match = disposition.match(/filename="?([^"]+)"?/);
      const filename = match?.[1] || "dev-package.zip";
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    });
  },

  async uploadFeaturePackage(threadId: string, file: File) {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE}/api/workflows/${threadId}/upload-feature`, {
      method: "POST",
      body: form,
    });
    if (!res.ok) {
      const body = await res.text();
      throw new Error(`${res.status}: ${body}`);
    }
    return res.json() as Promise<{
      thread_id: string;
      uploaded: boolean;
      filename: string;
    }>;
  },

  registerQaEnvironment(
    threadId: string,
    payload: {
      docker_image?: string | null;
      container_port?: number | null;
      qa_base_url?: string | null;
      use_demo_image?: boolean;
    }
  ) {
    return request<{
      thread_id: string;
      qa_env_ready: boolean;
      qa_base_url: string | null;
      qa_docker_image: string | null;
      qa_container_id: string | null;
      qa_env_source: string | null;
    }>(`/api/workflows/${threadId}/qa-environment`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  confirmFeatureDev(threadId: string, feedback = "") {
    return request<{ thread_id: string; status: string }>(
      `/api/confirm-feature-dev/${threadId}`,
      { method: "POST", body: JSON.stringify({ feedback }) }
    );
  },

  approveAutomation(
    threadId: string,
    payload: {
      feedback?: string;
      automation_code?: Record<string, unknown> | null;
    } = {}
  ) {
    return request<{ thread_id: string; status: string }>(
      `/api/approve-automation/${threadId}`,
      { method: "POST", body: JSON.stringify(payload) }
    );
  },

  confirmBugFix(threadId: string, feedback = "") {
    return request<{ thread_id: string; status: string }>(
      `/api/confirm-bug-fix/${threadId}`,
      { method: "POST", body: JSON.stringify({ feedback }) }
    );
  },

  getWorkflowResult(threadId: string) {
    return request<WorkflowResult>(`/api/workflows/${threadId}/result`);
  },

  getWorkflowJiraStatus(threadId: string) {
    return request<JiraTicketStatus>(`/api/workflows/${threadId}/jira-status`);
  },

  getJiraStatusByKey(issueKey: string) {
    return request<JiraTicketStatus>(`/api/jira-status/${encodeURIComponent(issueKey)}`);
  },
};
