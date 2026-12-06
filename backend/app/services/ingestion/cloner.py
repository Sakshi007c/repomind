"""Safe shallow git clone of a public repository.

SSRF defense: only hosts in ALLOWED_GIT_HOSTS are permitted; no
credentials, no SSH, no raw IPs. Clones are shallow, time-bounded, and
size-capped.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import tempfile
from dataclasses import dataclass
from urllib.parse import urlparse

from app.config import settings
from app.errors import UpstreamError, ValidationError
from app.logging_config import get_logger

log = get_logger("app.ingestion.cloner")


@dataclass
class ClonedRepo:
    workdir: str
    head_sha: str
    default_branch: str


def normalize_repo_url(remote_url: str) -> tuple[str, str]:
    """Validate a remote URL and return (clone_url, 'owner/repo' name)."""
    url = remote_url.strip()
    if url.endswith("/"):
        url = url[:-1]
    if not url.endswith(".git"):
        clone_url = url + ".git"
    else:
        clone_url = url

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValidationError("Only http(s) git URLs are supported.")
    if parsed.username or parsed.password:
        raise ValidationError("Credentials in the URL are not allowed.")

    host = (parsed.hostname or "").lower()
    if host not in settings.allowed_git_hosts_list:
        raise ValidationError(
            f"Host '{host}' is not allowed. Allowed: {', '.join(settings.allowed_git_hosts_list)}"
        )

    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise ValidationError("URL must look like https://host/owner/repo")
    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    return clone_url, f"{owner}/{repo}"


def _dir_size_mb(path: str) -> float:
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            fp = os.path.join(root, f)
            try:
                total += os.path.getsize(fp)
            except OSError:
                pass
    return total / (1024 * 1024)


async def _run_git(args: list[str], cwd: str | None = None, timeout: int | None = None) -> str:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "true"}
    proc = await asyncio.create_subprocess_exec(
        "git", *args,
        cwd=cwd,
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except TimeoutError:
        proc.kill()
        raise UpstreamError("git operation timed out") from None
    if proc.returncode != 0:
        raise UpstreamError(f"git failed: {stderr.decode()[:300]}")
    return stdout.decode().strip()


async def clone_repo(clone_url: str, branch: str | None = None) -> ClonedRepo:
    workdir = tempfile.mkdtemp(prefix="repomind_")
    args = ["clone", "--depth", "1", "--single-branch"]
    if branch:
        args += ["--branch", branch]
    args += [clone_url, workdir]

    try:
        log.info("cloning %s (branch=%s)", clone_url, branch or "default")
        await _run_git(args, timeout=settings.clone_timeout_seconds)

        size = _dir_size_mb(workdir)
        if size > settings.max_repo_mb:
            raise ValidationError(
                f"Repository is {size:.0f} MB, exceeds limit of {settings.max_repo_mb} MB."
            )

        head_sha = await _run_git(["rev-parse", "HEAD"], cwd=workdir, timeout=30)
        default_branch = await _run_git(
            ["rev-parse", "--abbrev-ref", "HEAD"], cwd=workdir, timeout=30
        )
        return ClonedRepo(workdir=workdir, head_sha=head_sha, default_branch=default_branch)
    except Exception:
        shutil.rmtree(workdir, ignore_errors=True)
        raise


def cleanup(workdir: str) -> None:
    shutil.rmtree(workdir, ignore_errors=True)
