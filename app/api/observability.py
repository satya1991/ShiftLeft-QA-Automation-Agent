from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.logging import logger

router = APIRouter(prefix="/api/observability", tags=["Observability"])


class ObservabilityStatus(BaseModel):
    enabled: bool
    project: str
    has_api_key: bool
    langsmith_url: str | None = None
    notice: str | None = None


class RunMetric(BaseModel):
    id: str
    name: str | None = None
    run_type: str | None = None
    status: str | None = None
    error: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    latency_ms: float | None = None
    total_tokens: int | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_cost: float | None = None
    trace_url: str | None = None
    tags: list[str] = Field(default_factory=list)


class ObservabilityMetrics(BaseModel):
    enabled: bool
    project: str
    langsmith_url: str | None = None
    run_count: int = 0
    success_count: int = 0
    error_count: int = 0
    avg_latency_ms: float | None = None
    total_tokens: int = 0
    total_cost: float | None = None
    runs: list[RunMetric] = Field(default_factory=list)
    notice: str | None = None


def _project_url(project: str) -> str:
    return f"https://smith.langchain.com/o/default/projects/p/{project}"


def _tracing_enabled() -> bool:
    return bool(settings.LANGCHAIN_TRACING_V2) and bool(
        (settings.LANGCHAIN_API_KEY or "").strip()
    )


def _client():
    from langsmith import Client

    api_key = (settings.LANGCHAIN_API_KEY or "").strip()
    if not api_key:
        raise HTTPException(status_code=400, detail="LANGCHAIN_API_KEY is not configured")
    return Client(api_key=api_key)


def _run_to_metric(run: Any, project: str) -> RunMetric:
    start = getattr(run, "start_time", None)
    end = getattr(run, "end_time", None)
    latency_ms = None
    if start and end:
        try:
            latency_ms = (end - start).total_seconds() * 1000.0
        except Exception:
            latency_ms = None

    extra = getattr(run, "extra", None) or {}

    total_tokens = getattr(run, "total_tokens", None)
    prompt_tokens = getattr(run, "prompt_tokens", None)
    completion_tokens = getattr(run, "completion_tokens", None)
    total_cost = getattr(run, "total_cost", None)

    if total_tokens is None and isinstance(extra, dict):
        usage_meta = extra.get("usage_metadata") or extra.get("token_usage") or {}
        if isinstance(usage_meta, dict):
            total_tokens = usage_meta.get("total_tokens") or usage_meta.get("totalTokens")
            prompt_tokens = prompt_tokens or usage_meta.get("input_tokens") or usage_meta.get(
                "prompt_tokens"
            )
            completion_tokens = completion_tokens or usage_meta.get(
                "output_tokens"
            ) or usage_meta.get("completion_tokens")

    status = getattr(run, "status", None)
    error = getattr(run, "error", None)
    if not status:
        status = "error" if error else "success"

    run_id = str(getattr(run, "id", "") or "")
    trace_id = str(getattr(run, "trace_id", None) or run_id)
    trace_url = (
        f"https://smith.langchain.com/public/traces/{trace_id}"
        if trace_id
        else None
    )
    # Prefer deep-link style used by app UI when available
    if run_id:
        trace_url = f"https://smith.langchain.com/o/default/projects/p/{project}/r/{run_id}"

    tags = list(getattr(run, "tags", None) or [])
    return RunMetric(
        id=run_id or "unknown",
        name=getattr(run, "name", None),
        run_type=getattr(run, "run_type", None),
        status=str(status),
        error=str(error) if error else None,
        start_time=start,
        end_time=end,
        latency_ms=round(latency_ms, 1) if latency_ms is not None else None,
        total_tokens=int(total_tokens) if total_tokens is not None else None,
        prompt_tokens=int(prompt_tokens) if prompt_tokens is not None else None,
        completion_tokens=int(completion_tokens) if completion_tokens is not None else None,
        total_cost=float(total_cost) if total_cost is not None else None,
        trace_url=trace_url,
        tags=[str(t) for t in tags],
    )


@router.get("/status", response_model=ObservabilityStatus)
def observability_status() -> ObservabilityStatus:
    enabled = _tracing_enabled()
    project = settings.LANGCHAIN_PROJECT or "shift-left-qa-platform"
    return ObservabilityStatus(
        enabled=enabled,
        project=project,
        has_api_key=bool((settings.LANGCHAIN_API_KEY or "").strip()),
        langsmith_url=_project_url(project) if enabled else None,
        notice=None
        if enabled
        else "Set LANGCHAIN_TRACING_V2=true and LANGCHAIN_API_KEY in .env, then restart the API.",
    )


def _ensure_project(client, project: str) -> None:
    try:
        client.read_project(project_name=project)
    except Exception as exc:
        if "not found" not in str(exc).lower():
            raise
        logger.info("Creating LangSmith project %s", project)
        client.create_project(project_name=project)


@router.get("/metrics", response_model=ObservabilityMetrics)
def observability_metrics(
    limit: int = Query(default=25, ge=1, le=100),
) -> ObservabilityMetrics:
    project = settings.LANGCHAIN_PROJECT or "shift-left-qa-platform"
    if not _tracing_enabled():
        return ObservabilityMetrics(
            enabled=False,
            project=project,
            notice="LangSmith tracing is disabled. Enable LANGCHAIN_TRACING_V2 and set LANGCHAIN_API_KEY.",
        )

    try:
        client = _client()
        _ensure_project(client, project)
        runs_iter = client.list_runs(
            project_name=project,
            is_root=True,
            limit=limit,
        )
        runs = list(runs_iter)
        if not runs:
            runs = list(
                client.list_runs(
                    project_name=project,
                    limit=limit,
                )
            )
    except Exception as exc:
        logger.exception("Failed to fetch LangSmith metrics")
        # Soft-fail so the drawer still opens with a clear notice.
        return ObservabilityMetrics(
            enabled=True,
            project=project,
            langsmith_url=_project_url(project),
            notice=f"Could not load LangSmith runs yet: {exc}",
        )

    metrics = [_run_to_metric(r, project) for r in runs]
    success = sum(1 for m in metrics if (m.status or "").lower() in ("success", "completed"))
    errors = sum(
        1
        for m in metrics
        if m.error or (m.status or "").lower() in ("error", "failed")
    )
    latencies = [m.latency_ms for m in metrics if m.latency_ms is not None]
    tokens = sum(m.total_tokens or 0 for m in metrics)
    costs = [m.total_cost for m in metrics if m.total_cost is not None]

    return ObservabilityMetrics(
        enabled=True,
        project=project,
        langsmith_url=_project_url(project),
        run_count=len(metrics),
        success_count=success,
        error_count=errors,
        avg_latency_ms=round(sum(latencies) / len(latencies), 1) if latencies else None,
        total_tokens=tokens,
        total_cost=round(sum(costs), 6) if costs else None,
        runs=metrics,
        notice=None
        if metrics
        else "No traces yet. Start a workflow to send LLM/agent runs to LangSmith.",
    )
