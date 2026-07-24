"""Launch a runnable QA target from a developer-uploaded package (any common format)."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.services.docker_qa_service import (
    DockerQAError,
    _docker_available,
    _free_host_port,
    wait_for_http,
)
from app.services.package_service import STORAGE_ROOT

logger = logging.getLogger(__name__)

QA_RUNS_DIR = STORAGE_ROOT / "qa_runs"


class PackageQAError(RuntimeError):
    pass


def _safe_extract_zip(zip_path: Path, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            name = Path(info.filename).as_posix().lstrip("/")
            if not name or ".." in name.split("/"):
                continue
            target = dest / name
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)

    # If the zip had a single top-level folder, use that as the app root.
    children = [p for p in dest.iterdir() if p.name not in {".DS_Store"}]
    if len(children) == 1 and children[0].is_dir():
        return children[0]
    return dest


def _find_file(root: Path, names: tuple[str, ...], max_depth: int = 3) -> Path | None:
    lowered = {n.lower() for n in names}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if len(rel.parts) - 1 > max_depth:
            continue
        if path.name.lower() in lowered:
            return path
    return None


def _find_html_root(root: Path) -> Path | None:
    for candidate in (
        root / "index.html",
        root / "public" / "index.html",
        root / "dist" / "index.html",
        root / "build" / "index.html",
        root / "www" / "index.html",
    ):
        if candidate.is_file():
            return candidate.parent
    found = _find_file(root, ("index.html",), max_depth=4)
    return found.parent if found else None


def detect_package_kind(app_root: Path) -> str:
    if _find_file(app_root, ("dockerfile",), max_depth=2):
        return "docker"
    if (app_root / "package.json").is_file() or _find_file(
        app_root, ("package.json",), max_depth=2
    ):
        return "node"
    if _find_file(
        app_root,
        ("requirements.txt", "pyproject.toml", "app.py", "main.py", "manage.py"),
        max_depth=2,
    ):
        return "python"
    if _find_html_root(app_root):
        return "static"
    # Loose HTML anywhere
    if list(app_root.rglob("*.html"))[:1]:
        return "static"
    raise PackageQAError(
        "Could not detect a runnable format in the uploaded package. "
        "Supported: Dockerfile, static HTML (index.html), Node (package.json), "
        "or Python (requirements.txt / app.py / main.py)."
    )


def _start_static(app_root: Path, host_port: int) -> subprocess.Popen:
    html_root = _find_html_root(app_root)
    if not html_root:
        # Serve whole tree; Playwright can still hit /somepage.html
        html_root = app_root
    return subprocess.Popen(
        [sys.executable, "-m", "http.server", str(host_port), "--bind", "127.0.0.1"],
        cwd=str(html_root),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0,
    )


def _read_package_json(app_root: Path) -> tuple[Path, dict[str, Any]]:
    pkg = app_root / "package.json"
    if not pkg.is_file():
        found = _find_file(app_root, ("package.json",), max_depth=2)
        if not found:
            raise PackageQAError("package.json not found")
        pkg = found
    data = json.loads(pkg.read_text(encoding="utf-8", errors="ignore") or "{}")
    return pkg.parent, data


def _start_node(app_root: Path, host_port: int) -> subprocess.Popen:
    root, data = _read_package_json(app_root)
    scripts = data.get("scripts") or {}

    # Prefer an already-built static export when present.
    for sub in ("dist", "build", "out", "public"):
        if (root / sub / "index.html").is_file():
            return _start_static(root / sub, host_port)

    npm = shutil.which("npm")
    if not npm:
        # Fall back to static if HTML exists
        if _find_html_root(root):
            return _start_static(root, host_port)
        raise PackageQAError("npm is not installed; cannot run Node package")

    install = subprocess.run(
        [npm, "install", "--ignore-scripts"],
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=600,
    )
    if install.returncode != 0:
        logger.warning("npm install failed: %s", install.stderr or install.stdout)

    env = os.environ.copy()
    env["PORT"] = str(host_port)
    env["HOST"] = "127.0.0.1"

    if "preview" in scripts:
        cmd = [npm, "run", "preview", "--", "--host", "127.0.0.1", "--port", str(host_port)]
    elif "start" in scripts:
        cmd = [npm, "run", "start"]
    elif "dev" in scripts:
        cmd = [npm, "run", "dev", "--", "--host", "127.0.0.1", "--port", str(host_port)]
    else:
        # npx serve as last resort
        cmd = [npm, "exec", "--", "serve", "-l", f"tcp://127.0.0.1:{host_port}", str(root)]

    return subprocess.Popen(
        cmd,
        cwd=str(root),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0,
    )


def _start_python(app_root: Path, host_port: int) -> subprocess.Popen:
    candidates = [
        app_root / "app.py",
        app_root / "main.py",
        app_root / "server.py",
        app_root / "wsgi.py",
    ]
    entry = next((p for p in candidates if p.is_file()), None)
    if entry is None:
        found = _find_file(app_root, ("app.py", "main.py", "server.py"), max_depth=2)
        entry = found
        if found:
            app_root = found.parent

    if entry is None:
        if _find_html_root(app_root):
            return _start_static(app_root, host_port)
        raise PackageQAError("No Python entrypoint (app.py/main.py) found in upload")

    env = os.environ.copy()
    env["PORT"] = str(host_port)
    env["HOST"] = "127.0.0.1"

    module = entry.stem
    # Prefer uvicorn when FastAPI-style module may exist; fall back to running the file.
    text = ""
    try:
        text = entry.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        pass

    if "FastAPI" in text or "flask" in text.lower() or "uvicorn" in text.lower():
        for attr in ("app", "application"):
            if f"{attr} =" in text or f"{attr}=" in text or f"def {attr}" in text:
                return subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        f"{module}:{attr}",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        str(host_port),
                    ],
                    cwd=str(app_root),
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                    if os.name == "nt"
                    else 0,
                )

    return subprocess.Popen(
        [sys.executable, str(entry)],
        cwd=str(app_root),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0,
    )


def _start_docker_from_dir(app_root: Path, thread_id: str, host_port: int) -> dict[str, Any]:
    if not _docker_available():
        raise PackageQAError("Docker is required to run an uploaded Dockerfile package")

    dockerfile = _find_file(app_root, ("dockerfile",), max_depth=2)
    if not dockerfile:
        raise PackageQAError("Dockerfile not found in upload")
    context = dockerfile.parent
    image_tag = f"shiftleft-upload-{thread_id[:8]}:latest"

    build = subprocess.run(
        ["docker", "build", "-t", image_tag, "-f", str(dockerfile), str(context)],
        capture_output=True,
        text=True,
        timeout=600,
    )
    if build.returncode != 0:
        raise PackageQAError(f"docker build failed: {build.stderr or build.stdout}")

    # Guess exposed port: default 80, else 3000/8000 common
    container_port = settings.DOCKER_QA_CONTAINER_PORT or 80
    name = f"shiftleft-upload-{thread_id[:8]}-{host_port}"
    run = subprocess.run(
        [
            "docker",
            "run",
            "-d",
            "--name",
            name,
            "-p",
            f"127.0.0.1:{host_port}:{container_port}",
            "--label",
            "shiftleft.qa=true",
            "--label",
            f"shiftleft.thread={thread_id}",
            image_tag,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if run.returncode != 0:
        # Retry with 3000 if 80 mapping failed due to EXPOSE mismatch — try both by
        # also attempting port 3000 once.
        alt_port = 3000 if container_port != 3000 else 8080
        run = subprocess.run(
            [
                "docker",
                "run",
                "-d",
                "--name",
                name,
                "-p",
                f"127.0.0.1:{host_port}:{alt_port}",
                "--label",
                "shiftleft.qa=true",
                image_tag,
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        container_port = alt_port
    if run.returncode != 0:
        raise PackageQAError(f"docker run failed: {run.stderr or run.stdout}")

    container_id = (run.stdout or "").strip()
    base_url = f"http://127.0.0.1:{host_port}"
    try:
        wait_for_http(base_url)
    except Exception:
        subprocess.run(["docker", "rm", "-f", container_id], capture_output=True)
        raise

    return {
        "qa_docker_image": image_tag,
        "qa_container_id": container_id,
        "qa_container_name": name,
        "qa_host_port": host_port,
        "qa_container_port": container_port,
        "qa_base_url": base_url,
        "qa_env_ready": True,
        "qa_env_source": "upload_docker",
        "qa_process_pid": None,
    }


def stop_local_qa_process(pid: int | None) -> None:
    if not pid:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True,
                text=True,
                timeout=30,
            )
        else:
            os.kill(pid, 15)
        logger.info("Stopped local QA process pid=%s", pid)
    except Exception:
        logger.warning("Failed to stop local QA process pid=%s", pid, exc_info=True)


def stop_qa_environment(
    *,
    container_id: str | None = None,
    process_pid: int | None = None,
) -> None:
    from app.services.docker_qa_service import stop_qa_container

    stop_qa_container(container_id)
    stop_local_qa_process(process_pid)


def start_qa_from_upload(
    *,
    thread_id: str,
    package_path: str | Path,
) -> dict[str, Any]:
    """
    Extract an uploaded feature package and start a local/Docker QA target.

    Supported formats:
    - Dockerfile → docker build & run
    - Static HTML (index.html / dist / build / public)
    - Node (package.json) → npm start/dev/preview or serve
    - Python (app.py / main.py / requirements.txt) → uvicorn or script
    """
    path = Path(package_path)
    if not path.is_file():
        raise PackageQAError(f"Uploaded package not found: {path}")

    run_dir = QA_RUNS_DIR / thread_id
    if run_dir.exists():
        shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True, exist_ok=True)

    if path.suffix.lower() == ".zip":
        app_root = _safe_extract_zip(path, run_dir / "extracted")
    else:
        # Single file upload — copy into run dir
        dest = run_dir / "extracted"
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest / path.name)
        if path.suffix.lower() in {".html", ".htm"}:
            (dest / "index.html").write_bytes(path.read_bytes())
        app_root = dest

    kind = detect_package_kind(app_root)
    host_port = _free_host_port()
    base_url = f"http://127.0.0.1:{host_port}"
    logger.info(
        "Starting QA from upload thread=%s kind=%s root=%s port=%s",
        thread_id,
        kind,
        app_root,
        host_port,
    )

    if kind == "docker":
        return _start_docker_from_dir(app_root, thread_id, host_port)

    if kind == "static":
        proc = _start_static(app_root, host_port)
        source = "upload_static"
    elif kind == "node":
        proc = _start_node(app_root, host_port)
        source = "upload_node"
    elif kind == "python":
        proc = _start_python(app_root, host_port)
        source = "upload_python"
    else:
        raise PackageQAError(f"Unsupported package kind: {kind}")

    try:
        wait_for_http(base_url, timeout_sec=settings.DOCKER_QA_HEALTH_TIMEOUT_SEC)
    except Exception as exc:
        stop_local_qa_process(proc.pid)
        raise PackageQAError(
            f"Uploaded {kind} package started but did not become healthy at {base_url}: {exc}"
        ) from exc

    return {
        "qa_docker_image": None,
        "qa_container_id": None,
        "qa_container_name": None,
        "qa_host_port": host_port,
        "qa_container_port": host_port,
        "qa_base_url": base_url,
        "qa_env_ready": True,
        "qa_env_source": source,
        "qa_process_pid": proc.pid,
    }


def ensure_qa_target_from_state(state: dict[str, Any]) -> dict[str, Any] | None:
    """
    If no live QA URL is set but an uploaded package exists, start it.
    Returns env update dict, or None if already ready / nothing to start.
    """
    if state.get("qa_base_url") and state.get("qa_env_ready"):
        return None

    from app.services.package_service import resolve_tested_package_path

    package = resolve_tested_package_path(state)
    # Prefer current upload path when present
    current = state.get("feature_package_path")
    if current and Path(str(current)).is_file():
        package = Path(str(current))
    if not package or not Path(package).is_file():
        return None

    thread_id = str(state.get("thread_id") or "unknown")
    # Stop any previous ephemeral env first
    stop_qa_environment(
        container_id=state.get("qa_container_id"),
        process_pid=state.get("qa_process_pid"),
    )
    return start_qa_from_upload(thread_id=thread_id, package_path=package)
