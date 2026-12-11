#!/usr/bin/env python3
"""
github_api.py -- minimal GitHub REST API client for the build_launcher.pyw
remote-build trigger. stdlib only (urllib), no 'requests' dependency.

Security note on the redirect handling below: artifact and log downloads
are served from api.github.com but the actual bytes live on a separate
storage host (a signed, time-limited URL). We deliberately do NOT let
urllib auto-follow that redirect with our Authorization header attached --
that would send the GitHub token to a third-party host. Instead we catch
the redirect ourselves, read the Location header, and issue a second,
*unauthenticated* request to fetch the file.
"""
import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

API = "https://api.github.com"
API_VERSION = "2022-11-28"

# GitHub's own 504 body literally says "try resubmitting your request" --
# these are the status codes that mean "the request probably never reached
# GitHub's application layer at all" rather than "GitHub looked at this and
# said no". Retrying those is safe and is what GitHub itself asks for;
# anything else (401/403/404/422...) is a real answer and must NOT be retried.
_RETRYABLE_STATUSES = (429, 500, 502, 503, 504)
_MAX_ATTEMPTS = 5          # 1 try + 4 retries
_BACKOFF_BASE_S = 2        # 2s, 4s, 8s, 16s


class GithubApiError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": API_VERSION,
        "User-Agent": "doom-idle-build-launcher",
    }


# Optional sink for a one-line human-readable message on every retry, so a
# caller (setup_and_build.pyw) can surface "GitHub returned a 504, retrying
# in 4s..." in its own log/GUI instead of the whole run dying silently-ish
# with a raw traceback, which is what happened before this existed.
_log_hook = lambda msg: None  # noqa: E731


def set_log_hook(fn):
    global _log_hook
    _log_hook = fn if fn is not None else (lambda msg: None)


def _request(method, path, token, body=None, expect=(200, 201, 202, 204)):
    url = path if path.startswith("http") else API + path
    data = json.dumps(body).encode("utf-8") if body is not None else None

    attempt = 0
    while True:
        attempt += 1
        req = urllib.request.Request(url, data=data, method=method, headers=_headers(token))
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                code = resp.getcode()
            break
        except urllib.error.HTTPError as e:
            raw = e.read()
            code = e.code
            if code in expect:
                break
            if code in _RETRYABLE_STATUSES and attempt < _MAX_ATTEMPTS:
                wait_s = _BACKOFF_BASE_S * (2 ** (attempt - 1))
                _log_hook(f"{method} {path} -> HTTP {code} (transient) -- "
                         f"retrying in {wait_s}s (attempt {attempt}/{_MAX_ATTEMPTS})")
                time.sleep(wait_s)
                continue
            msg = raw.decode("utf-8", "replace")
            suffix = f" (gave up after {attempt} attempts)" if attempt > 1 else ""
            raise GithubApiError(f"{method} {path} -> HTTP {code}{suffix}: {msg[:500]}") from None
        except urllib.error.URLError as e:
            # DNS hiccup, connection reset, read timeout, etc. -- same idea
            # as a 5xx: the request may never have been processed at all.
            if attempt < _MAX_ATTEMPTS:
                wait_s = _BACKOFF_BASE_S * (2 ** (attempt - 1))
                _log_hook(f"{method} {path} -> network error ({e.reason}) -- "
                         f"retrying in {wait_s}s (attempt {attempt}/{_MAX_ATTEMPTS})")
                time.sleep(wait_s)
                continue
            raise GithubApiError(f"{method} {path} -> network error after {attempt} attempts: {e.reason}") from None

    if code not in expect:
        raise GithubApiError(f"{method} {path} -> unexpected HTTP {code}")
    if not raw:
        return code, None
    try:
        return code, json.loads(raw)
    except json.JSONDecodeError:
        return code, raw


def _download_with_redirect(url, token):
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers=_headers(token))
    try:
        resp = opener.open(req, timeout=30)
        return resp.read()
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            location = e.headers.get("Location")
            if not location:
                raise GithubApiError(f"redirect from {url} had no Location header")
            with urllib.request.urlopen(location, timeout=60) as resp2:
                return resp2.read()
        raise GithubApiError(f"GET {url} -> HTTP {e.code}: {e.read()[:300]}") from None


def get_authenticated_login(token):
    """Who this token actually authenticates as -- confirms the token is
    valid at all, independent of any specific repo."""
    _, body = _request("GET", "/user", token, expect=(200,))
    return body.get("login")


def get_repo_permissions(owner, repo, token):
    """The authenticated token's actual permissions on this exact repo, as
    GitHub reports them -- not inferred from a git error string. Returns
    None if the repo lookup itself fails (e.g. doesn't exist)."""
    try:
        _, body = _request("GET", f"/repos/{owner}/{repo}", token, expect=(200,))
    except GithubApiError:
        return None
    return body.get("permissions")


def repo_exists(owner, repo, token):
    try:
        _request("GET", f"/repos/{owner}/{repo}", token, expect=(200,))
        return True
    except GithubApiError as e:
        if "HTTP 404" in str(e):
            return False
        raise


def create_repo(repo, token, private=True):
    try:
        _, body = _request("POST", "/user/repos", token,
                           body={"name": repo, "private": private, "auto_init": True},
                           expect=(201,))
        return body
    except GithubApiError as e:
        if "HTTP 404" in str(e):
            # Confirmed, documented GitHub behavior: fine-grained Personal
            # Access Tokens cannot create repositories via this endpoint at
            # all (classic tokens and GitHub Apps can) -- and GitHub
            # returns 404 here rather than 403 for it, which reads as
            # "wrong URL" when it actually means "wrong token type".
            raise GithubApiError(
                "Could not create the repository (HTTP 404 on repo creation). This is a known GitHub "
                "limitation: fine-grained Personal Access Tokens cannot create new repositories at all -- "
                "only classic tokens can. Two fixes: (1) create the empty repo yourself on github.com first, "
                "then re-run this -- it will skip creation and just push to it, or (2) generate a classic "
                "token instead (github.com -> Settings -> Developer settings -> Personal access tokens -> "
                "Tokens (classic) -> Generate new token (classic), scopes 'repo' + 'workflow')."
            ) from None
        raise


def trigger_workflow(owner, repo, workflow_file, ref, token):
    dispatch_time = datetime.now(timezone.utc)
    _request("POST", f"/repos/{owner}/{repo}/actions/workflows/{workflow_file}/dispatches",
             token, body={"ref": ref}, expect=(204,))
    return dispatch_time


def find_triggered_run(owner, repo, workflow_file, dispatch_time, token, retries=30, delay_s=3):
    """30x3s=90s, not 10x3s=30s -- a real run showed 30s wasn't always enough
    (a workflow file's very first dispatch after being pushed can take a
    while to register). If it still times out, don't just say "timed out":
    check once, broadly, whether ANY run exists for this repo at all, which
    tells the difference between "just slow" and "Actions may be disabled
    for this repo" -- two very different problems with the same symptom."""
    for _ in range(retries):
        _, body = _request(
            "GET",
            f"/repos/{owner}/{repo}/actions/workflows/{workflow_file}/runs"
            f"?event=workflow_dispatch&per_page=5", token)
        for run in body.get("workflow_runs", []):
            created = datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
            if created >= dispatch_time:
                return run
        time.sleep(delay_s)

    actions_url = f"https://github.com/{owner}/{repo}/actions"
    try:
        _, any_body = _request("GET", f"/repos/{owner}/{repo}/actions/runs?per_page=5", token)
        any_runs = any_body.get("workflow_runs", [])
    except GithubApiError:
        any_runs = []
    if any_runs:
        hint = (f"Found {len(any_runs)} run(s) for this repo already, just none matching this exact "
                f"dispatch yet -- it may simply still be registering. Check {actions_url} directly; "
                "if a run is listed there, re-running this tool should pick it up as already in progress "
                "or find the newly-appeared run on the next attempt.")
    else:
        hint = (f"No runs at all exist for this repository yet, which can mean Actions is disabled for it: "
                f"check {owner}/{repo} -> Settings -> Actions -> General -> make sure it's not set to "
                f"'Disable actions'. Also check {actions_url} directly.")
    raise GithubApiError(f"Timed out after {retries * delay_s}s waiting for the dispatched run to appear. {hint}")


def poll_run(owner, repo, run_id, token, on_update=None, interval_s=15, timeout_s=1500):
    start = time.time()
    last_status = None
    while True:
        _, run = _request("GET", f"/repos/{owner}/{repo}/actions/runs/{run_id}", token)
        if run["status"] != last_status:
            last_status = run["status"]
            if on_update:
                on_update(last_status)
        if run["status"] == "completed":
            return run
        if time.time() - start > timeout_s:
            raise GithubApiError(f"timed out after {timeout_s}s waiting for run {run_id} "
                                 f"(last status: {run['status']}) -- check {run.get('html_url')}")
        time.sleep(interval_s)


def list_artifacts(owner, repo, run_id, token):
    _, body = _request("GET", f"/repos/{owner}/{repo}/actions/runs/{run_id}/artifacts", token)
    return body.get("artifacts", [])


def download_artifact(archive_download_url, token, dest_path):
    data = _download_with_redirect(archive_download_url, token)
    with open(dest_path, "wb") as f:
        f.write(data)
    return dest_path


def get_failed_job_logs(owner, repo, run_id, token):
    _, body = _request("GET", f"/repos/{owner}/{repo}/actions/runs/{run_id}/jobs", token)
    failed_jobs = [j for j in body.get("jobs", []) if j.get("conclusion") == "failure"]
    if not failed_jobs:
        failed_jobs = body.get("jobs", [])
    chunks = []
    for job in failed_jobs:
        url = f"{API}/repos/{owner}/{repo}/actions/jobs/{job['id']}/logs"
        try:
            raw = _download_with_redirect(url, token)
            chunks.append(f"===== job: {job['name']} (conclusion: {job.get('conclusion')}) =====\n"
                         + raw.decode("utf-8", "replace"))
        except GithubApiError as e:
            chunks.append(f"===== job: {job['name']} -- could not fetch log: {e} =====")
    return "\n\n".join(chunks) if chunks else "(no job log available)"
