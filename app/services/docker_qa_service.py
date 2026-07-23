"""Start / stop ephemeral Docker QA environments for Playwright validation."""

from __future__ import annotations

import logging
import socket
import subprocess
import time
import uuid
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class DockerQAError(RuntimeError):
    pass


def _docker_available() -> bool:
    try:
        r = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        return r.returncode == 0
    except Exception:
        return False


def _free_host_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def ensure_demo_image(image: str | None = None) -> str:
    """Build the local demo login image if missing."""
    tag = image or settings.DOCKER_QA_DEFAULT_IMAGE
    inspect = subprocess.run(
        ["docker", "image", "inspect", tag],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if inspect.returncode == 0:
        return tag

    demo_dir = settings.PROJECT_ROOT / "demo_qa_app"
    if not demo_dir.exists():
        raise DockerQAError(f"Demo app directory missing: {demo_dir}")

    logger.info("Building demo QA image %s from %s", tag, demo_dir)
    build = subprocess.run(
        ["docker", "build", "-t", tag, str(demo_dir)],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if build.returncode != 0:
        raise DockerQAError(f"Failed to build demo image: {build.stderr or build.stdout}")
    return tag


def wait_for_http(url: str, timeout_sec: int | None = None) -> None:
    timeout_sec = timeout_sec or settings.DOCKER_QA_HEALTH_TIMEOUT_SEC
    deadline = time.time() + timeout_sec
    last_err = ""
    while time.time() < deadline:
        try:
            with httpx.Client(timeout=3.0, follow_redirects=True) as client:
                res = client.get(url)
                if res.status_code < 500:
                    return
                last_err = f"HTTP {res.status_code}"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(1)
    raise DockerQAError(f"QA environment not healthy at {url}: {last_err}")


def start_qa_container(
    *,
    thread_id: str,
    image: str | None = None,
    container_port: int | None = None,
    ensure_demo: bool = True,
) -> dict[str, Any]:
    if not settings.DOCKER_QA_ENABLED:
        raise DockerQAError("Docker QA is disabled (DOCKER_QA_ENABLED=false)")
    if not _docker_available():
        raise DockerQAError("Docker daemon is not available")

    image_tag = image or settings.DOCKER_QA_DEFAULT_IMAGE
    if ensure_demo and image_tag == settings.DOCKER_QA_DEFAULT_IMAGE:
        image_tag = ensure_demo_image(image_tag)

    port = container_port or settings.DOCKER_QA_CONTAINER_PORT
    host_port = _free_host_port()
    name = f"shiftleft-qa-{thread_id[:8]}-{uuid.uuid4().hex[:6]}"

    cmd = [
        "docker", "run", "-d",
        "--name", name,
        "-p", f"127.0.0.1:{host_port}:{port}",
        "--label", "shiftleft.qa=true",
        "--label", f"shiftleft.thread={thread_id}",
        image_tag,
    ]
    logger.info("Starting QA container: %s", " ".join(cmd))
    run = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if run.returncode != 0:
        raise DockerQAError(f"docker run failed: {run.stderr or run.stdout}")

    container_id = (run.stdout or "").strip()
    base_url = f"http://127.0.0.1:{host_port}"
    try:
        wait_for_http(base_url)
    except Exception:
        stop_qa_container(container_id)
        raise

    return {
        "qa_docker_image": image_tag,
        "qa_container_id": container_id,
        "qa_container_name": name,
        "qa_host_port": host_port,
        "qa_container_port": port,
        "qa_base_url": base_url,
        "qa_env_ready": True,
        "qa_env_source": "docker",
    }


def register_external_qa_url(url: str) -> dict[str, Any]:
    cleaned = (url or "").strip().rstrip("/")
    if not cleaned.startswith(("http://", "https://")):
        raise DockerQAError("qa_base_url must start with http:// or https://")
    wait_for_http(cleaned)
    return {
        "qa_docker_image": None,
        "qa_container_id": None,
        "qa_container_name": None,
        "qa_host_port": None,
        "qa_container_port": None,
        "qa_base_url": cleaned,
        "qa_env_ready": True,
        "qa_env_source": "external",
    }


def stop_qa_container(container_id: str | None) -> None:
    if not container_id:
        return
    try:
        subprocess.run(
            ["docker", "rm", "-f", container_id],
            capture_output=True,
            text=True,
            timeout=60,
        )
        logger.info("Stopped QA container %s", container_id[:12])
    except Exception:
        logger.warning("Failed to stop QA container %s", container_id, exc_info=True)
