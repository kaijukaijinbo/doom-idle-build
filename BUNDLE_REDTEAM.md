# BUNDLE_REDTEAM.md

**Note:** `build_launcher.pyw` and `install_and_log.py` were later merged into
one script, `setup_and_build.pyw`, in response to real user feedback that
running two separate scripts in a specific order was confusing. Every
pre-empt below described as living in `build_launcher.pyw` now lives in
`setup_and_build.pyw` unchanged in substance — this analysis wasn't
invalidated by the merge, just relocated.

43 failure modes across the four requested categories (minimum was 25). Every
"Pre-empt" is a concrete action already taken in this bundle, unless marked
**cannot prevent** (the only permitted exception) or **BUNDLE_TODO** (a real
gap, listed in full in BUNDLE_TODO.md, not silently dropped).

---

## USER MACHINE / ENVIRONMENT

### 1. No Python installed
- **Symptom:** double-clicking `build_launcher.pyw` does nothing, or "pythonw.exe is not recognized".
- **Cause:** Python not installed, or no file association for `.pyw`.
- **Pre-empt:** **cannot prevent** — nothing runs until Python exists. README states the version prerequisite with a download link and the "Add Python to PATH" checkbox step.
- **Detect:** no log is possible yet; this is the one genuinely undetectable case, since nothing executed.

### 2. Python installed but not on PATH
- **Symptom:** "not recognized as an internal or external command" from a shell; double-click may still work via file association.
- **Cause:** installer's "Add to PATH" checkbox was unchecked.
- **Pre-empt:** README recommends double-click (uses the file association, not PATH) as the primary launch method; `run_build_launcher.cmd` tries the `py -3` launcher (installed to a fixed location independent of PATH) before giving up.
- **Detect:** `run_build_launcher.cmd` logs which interpreter it found, or didn't, to `.log/build_launcher.log`.

### 3. Wrong Python version (<3.10)
- **Symptom:** SyntaxError on import, or subtle tkinter/pathlib behavior differences.
- **Cause:** an old Python install.
- **Pre-empt:** `build_launcher.pyw` checks `sys.version_info` as the very first thing, before any other import, and shows a message box + logs the exact version found vs. required, then exits cleanly instead of failing deeper in with a confusing traceback.
- **Detect:** `.log/build_launcher.log`'s first line always records the running Python version.

### 4. tkinter missing
- **Symptom:** `ImportError: No module named 'tkinter'` — unhandled, this crashes with no window and no visible message at all.
- **Cause:** a minimal/embeddable Python install, or a stripped distribution.
- **Pre-empt:** the tkinter import is wrapped in try/except; on failure it logs the error and falls back to a plain console (`input()`-based) version of the same flow, so the tool still works without a GUI.
- **Detect:** `.log/build_launcher.log` names the missing module and which fallback path was taken.

### 5. pip not available
- **Symptom:** "No module named pip".
- **Cause:** Python installed without pip.
- **Pre-empt:** `install_and_log.py` runs `python -m ensurepip --upgrade` first, before attempting the real install.
- **Detect:** `.log/install.log` records the ensurepip attempt and result.

### 6. No internet access
- **Symptom:** pip install hangs or times out; git push fails; API calls fail.
- **Cause:** offline machine.
- **Pre-empt:** **cannot prevent**; `install_and_log.py` sets an explicit pip timeout (`--timeout 15`) so it fails fast instead of hanging indefinitely with no log entry.
- **Detect:** `.log/install.log` shows the timeout explicitly.

### 7. Corporate proxy blocks pypi or github.com
- **Symptom:** connection refused/reset, often after a long hang.
- **Cause:** network policy.
- **Pre-empt:** README names the two destinations that must be allowlisted (`pypi.org`/`files.pythonhosted.org`, `github.com`/`api.github.com`); all HTTP calls use short timeouts so failures surface quickly.
- **Detect:** the logged error names the exact host that failed, giving the user something concrete for an IT ticket.

### 8. Windows Defender / SmartScreen blocks the .exe
- **Symptom:** "Windows protected your PC" on first run, or silent deletion on download.
- **Cause:** unsigned PyInstaller executables are routinely flagged — not a bug specific to this project.
- **Pre-empt:** **cannot prevent** without paid code-signing (out of scope, listed in BUNDLE_TODO.md); README documents the "More info → Run anyway" path and that this is expected.
- **Detect:** `collect_logs.py` reminds the user to check Windows Security → Protection History if the `.exe` goes missing after an apparently successful build.

### 9. Antivirus quarantines the .exe or the .vbs
- **Symptom:** the file vanishes from `bin/` (or `Launch.vbs` vanishes) shortly after being written.
- **Cause:** heuristic AV flagging — both VBS launchers and PyInstaller executables are common false-positive targets.
- **Pre-empt:** **cannot prevent**; `build_launcher.pyw` re-checks the extracted `.exe` exists immediately after extraction and logs a specific "file disappeared right after extraction — check AV quarantine" message instead of a generic file-not-found error showing up later.
- **Detect:** `.log/github_build.log` names the exact expected path and whether it was present right after writing.

### 10. Group policy disables Windows Script Host (VBS won't run at all)
- **Symptom:** double-clicking `Launch.vbs` does nothing, or a policy-restriction dialog appears.
- **Cause:** corporate/managed-machine policy.
- **Pre-empt:** **cannot prevent**; README documents running `bin/DOOM_IDLE.exe` directly as the diagnostic/fallback path.
- **Detect:** this leaves no application log at all (WSH refuses before anything runs) — README names "nothing happens, no window, no log" as the specific signature of this cause, so the absence of a log is itself diagnostic.

### 11. Non-ASCII characters in the username or install path
- **Symptom:** UnicodeDecodeError, or garbled paths in log output.
- **Cause:** a Windows username containing non-ASCII characters.
- **Pre-empt:** every Python `open()` in this tooling specifies `encoding="utf-8"` explicitly, never the platform default; `Launch.vbs` uses `FileSystemObject`'s own path handling, which is Unicode-native.
- **Detect:** if it still happens, the captured traceback names the exact path and byte position.

### 12. Spaces in the install path
- **Symptom:** commands silently truncate at the first space.
- **Cause:** unquoted paths in a batch/VBS command.
- **Pre-empt:** already required of `Launch.vbs` itself (master brief §12); `run_build_launcher.cmd` quotes every path; Python's `subprocess.run()` calls use an argv list, not a shell string, so this bug class doesn't apply there at all.
- **Detect:** master brief acceptance test 5 (run from a path containing spaces) covers this directly.

### 13. Long path > 260 chars (Windows MAX_PATH)
- **Symptom:** "The system cannot find the path specified" despite the file existing.
- **Cause:** deep extraction path + long project name exceeding legacy MAX_PATH.
- **Pre-empt:** README recommends extracting near the drive root (e.g. `C:\Games\DOOM_IDLE`); `extract_all.py` checks the resulting path length for every file and logs a warning the moment any path exceeds 255 characters.
- **Detect:** `.log/extract.log` flags the exact offending path and its length.

### 14. OneDrive-synced folder with path redirection
- **Symptom:** files appear to extract but are "cloud-only" placeholders that fail to open; intermittent "file in use" errors.
- **Cause:** Windows "Files On-Demand", or OneDrive locking a file mid-sync.
- **Pre-empt:** README recommends a non-synced folder; `extract_all.py` reads back each file's size immediately after writing and logs a mismatch if it doesn't match the expected size.
- **Detect:** `.log/extract.log` shows the per-file size check.

---

## REPO / GIT

### 15. GitHub PAT invalid or expired
- **Symptom:** `GithubApiError` on HTTP 401.
- **Cause:** typo, expiry, or revocation.
- **Pre-empt:** the very first API call (`repo_exists`) surfaces this before any git operation runs, so the user is never left with a half-pushed repo; the message explicitly says "token invalid or expired" rather than a generic error.
- **Detect:** `.log/build_launcher.log` records the HTTP status and failing path — never the token itself.

### 16. PAT missing `repo` scope
- **Symptom:** HTTP 403/404 on repo creation or push.
- **Cause:** token created with insufficient scopes.
- **Pre-empt:** README states the exact two required scopes; a 403 on `create_repo` names `repo` scope specifically as the likely cause.
- **Detect:** `.log/build_launcher.log`.

### 17. PAT missing `workflow` scope
- **Symptom:** git push specifically rejected with GitHub's own message: *"refusing to allow a Personal Access Token to create or update workflow `.github/workflows/...` without `workflow` scope"* — distinct from a generic push failure.
- **Cause:** token created with `repo` but not `workflow` (an easy mistake — they're separate checkboxes).
- **Pre-empt:** `git_push()` detects "workflow" + "scope" in git's stderr and raises a targeted message naming the exact fix, instead of surfacing git's raw (easy-to-miss) text.
- **Detect:** `.log/build_launcher.log` quotes git's original error plus the plain-English translation.

### 18. PAT is fine-grained and scoped wrong
- **Symptom:** assorted 403s on operations a classic PAT would allow.
- **Cause:** fine-grained PATs need Contents (R/W), Actions (R/W), and Administration (write, only for repo creation) set explicitly per-repository — easy to miss one.
- **Pre-empt:** README recommends a classic PAT specifically for this tool, sidestepping the fine-grained permission matrix entirely.
- **Detect:** falls through to the generic 403 handling above.

### 19. Repo name already exists under a different owner
- **Symptom:** no error (it's a different repo) — but the user may not notice they used the wrong owner.
- **Cause:** typo in the owner/repo field.
- **Pre-empt:** `build_launcher.pyw` echoes the resolved `owner/repo` back as its first status/log line, before anything else happens.
- **Detect:** `.log/build_launcher.log`'s first entries always show the exact string entered.

### 20. Repo created public by mistake (privacy leak of the reference images)
- **Symptom:** none visible — this is a silent risk, not a crash.
- **Cause:** a bug, or a changed default, in `create_repo`'s `private=True`.
- **Pre-empt:** `create_repo` is hardcoded `private=True` with **no code path in the GUI to override it**; `.gitignore` excludes `art_source/reference_uploads/` regardless, so even a visibility bug wouldn't publish the raw references; `git_push()` reads the repo's visibility back from the API right after creation and refuses to push if it is ever not private.
- **Detect:** `.log/build_launcher.log` logs the confirmed visibility on every run.

### 21. git push rejected (protected branch, force-push disabled)
- **Symptom:** "protected branch hook declined" or similar.
- **Cause:** branch protection enabled on `main`, e.g. because this repo is shared with other work.
- **Pre-empt:** README recommends a dedicated, otherwise-empty repo for this tool — it force-pushes by design, which is unsuitable for a shared repo (noted in BUNDLE_TODO.md); the real git rejection reason is surfaced as-is.
- **Detect:** `.log/build_launcher.log`.

### 22. Local git not installed
- **Symptom:** `FileNotFoundError` / "git is not recognized".
- **Cause:** Git for Windows not installed.
- **Pre-empt:** `run_git()` checks `shutil.which("git")` before the first call and raises a specific, actionable message with a download link, instead of a raw `FileNotFoundError`.
- **Detect:** `.log/build_launcher.log` names this specifically.

### 23. Local git configured but no user.email/user.name
- **Symptom:** "Please tell me who you are" from `git commit`.
- **Cause:** a fresh Git for Windows install with no global identity configured.
- **Pre-empt:** on this specific commit error, `git_push()` sets a **local (repo-scoped, not global)** placeholder identity automatically and retries once — the user never has to configure git globally just to use this tool.
- **Detect:** `.log/build_launcher.log` notes when the fallback identity was used.

### 24. Network/VPN blocks github.com specifically
- **Symptom:** timeouts on git/API calls while other internet access works fine.
- **Cause:** VPN split-tunneling or a firewall rule specific to github.com.
- **Pre-empt:** **cannot prevent**; error messages name `github.com`/`api.github.com` explicitly, distinguishing this from a fully offline machine (item 6).
- **Detect:** `.log/build_launcher.log`.

### 25. Rate limited on the GitHub API
- **Symptom:** HTTP 403 with a rate-limit-specific body.
- **Cause:** too many requests in a short window.
- **Pre-empt:** `_request()` checks the `X-RateLimit-Remaining` response header and, if near zero, raises a message stating exactly when the limit resets (from `X-RateLimit-Reset`) instead of a generic 403.
- **Detect:** `.log/build_launcher.log`.

---

## WORKFLOW (GitHub Actions)

### 26. Workflow YAML fails schema validation
- **Symptom:** the dispatch call errors, or the run immediately shows "invalid workflow file".
- **Cause:** a YAML syntax error, or an Actions-schema violation from a future edit.
- **Pre-empt:** `verify_bundle.py` parses the workflow YAML with a real YAML parser before every bundle is produced (see the verification report) — this catches syntax errors but not every Actions-specific schema rule, which only GitHub itself fully validates.
- **Detect:** if it still happens, the run shows `conclusion: failure` with GitHub's own schema-error text, surfaced by `get_failed_job_logs`.

### 27. requirements.txt install fails on the Windows runner
- **Symptom:** failure in the "Install build dependencies" step.
- **Cause:** a dependency with no pre-built Windows wheel for the runner's Python version.
- **Pre-empt:** `requirements.txt` is pinned to Pillow/numpy, both of which ship Windows wheels for every currently-supported Python version, specifically to avoid this; **not fully preventable in general** if a future dependency lacks a Windows wheel.
- **Detect:** the step's own log names the exact package and error.

### 28. PyInstaller fails to find a hidden import
- **Symptom:** build succeeds, `.exe` crashes immediately with `ModuleNotFoundError`.
- **Cause:** PyInstaller's static analysis misses a dynamically-imported module.
- **Pre-empt:** **BUNDLE_TODO** — the engine doesn't exist yet; once it does, its PyInstaller invocation should list any dynamic imports via `--hidden-import` explicitly.
- **Detect:** this surfaces at runtime, not build time — `.log/runtime.log` (once F exists) is where this is caught, which is exactly why runtime logging matters here.

### 29. PyInstaller builds but the .exe crashes on launch
- **Symptom:** window flashes and closes, or nothing visible happens.
- **Cause:** a missing DLL or an unhandled startup exception.
- **Pre-empt:** **BUNDLE_TODO** — the engine's own `main()` should wrap itself in try/except writing to `.log/runtime.log` before exiting, the same pattern `build_launcher.pyw` already uses; specified in LOG_SCHEMA.md now, implemented with F.
- **Detect:** `.log/runtime.log`.

### 30. Workflow times out (GitHub's default is 6 hours)
- **Symptom:** run shows cancelled/timed-out after 6 hours.
- **Cause:** a hang, e.g. pip waiting on an interactive prompt.
- **Pre-empt:** fixed in this pass — `build_windows_exe.yml` now sets `timeout-minutes: 20` at the job level, so a hang fails in 20 minutes, not 6 hours.
- **Detect:** `poll_run()`'s own client-side timeout (25 min) would also fire and report to the user independently of GitHub's limit.

### 31. Artifact upload fails
- **Symptom:** workflow shows success but `list_artifacts()` returns empty.
- **Cause:** the upload-artifact step itself fails (quota, transient issue) even though the build step before it succeeded.
- **Pre-empt:** `build_launcher.pyw` already checks for exactly this case ("Build succeeded but no artifact was published") instead of assuming success implies an artifact exists.
- **Detect:** `.log/build_launcher.log`; the workflow run page also shows the upload step's own status.

### 32. Artifact exceeds the per-artifact size limit
- **Symptom:** the upload-artifact step fails with a size error.
- **Cause:** once the 128 real creature PNGs (and everything else) replace today's temp placeholders, the committed repo (and thus the build context) grows — though the artifact itself is just the one `.exe`, which PyInstaller bundles regardless of source-asset count.
- **Pre-empt:** **BUNDLE_TODO** — worth re-checking once real art lands in deliverable F/final-art commissioning, but lower risk than it first looks since the artifact is a single bundled executable, not the raw asset tree.
- **Detect:** the upload-artifact step's own error names the size.

### 33. Runner out of disk
- **Symptom:** the build step fails with a disk-space error.
- **Cause:** unlikely for this project's size; GitHub-hosted Windows runners have a fixed disk allocation.
- **Pre-empt:** the workflow only builds from already-committed assets — it does not regenerate art on the runner — keeping disk usage to Python + pip packages + the repo itself, well within normal runner limits.
- **Detect:** the failing step's log names the disk error directly.

### 34. Workflow dispatch succeeded but no run appeared within the polling window
- **Symptom:** `GithubApiError`: "timed out waiting for the dispatched run to appear".
- **Cause:** a GitHub-side registration delay, or the dispatch didn't match a workflow (wrong filename/ref).
- **Pre-empt:** `find_triggered_run` already retries (10 × 3s = 30s); the error message names the exact workflow filename and ref used, so a mismatch is diagnosable by hand.
- **Detect:** `.log/build_launcher.log`.

### 34b. The dispatch POST itself fails with a transient 5xx (real run, this pass)
- **Symptom:** `GithubApiError('POST .../dispatches -> HTTP 504: ... "Please try resubmitting your request" ...')` — a raw, unhandled crash straight out of `trigger_workflow`, distinct from #34 (which assumes the POST itself succeeded and only the *run* is slow to appear). This is a different failure that nothing previously here covered: everything up to this point (push, permission check) had already succeeded.
- **Cause:** GitHub's own API occasionally 5xx's a request that never reached its application layer at all — not specific to this repo, this token, or anything in this bundle. GitHub's own error body says as much.
- **Pre-empt:** `_request()` in `github_api.py` now retries any of 429/500/502/503/504, and `urllib.error.URLError` (DNS/connection/read-timeout), up to 4 times with exponential backoff (2s/4s/8s/16s) before giving up — exactly what GitHub's own error message asks for. A real 401/403/404/422 is never retried; only responses that plausibly mean "the request didn't land" are. Each retry is surfaced via `set_log_hook()` to `setup_and_build.pyw`'s own log instead of happening invisibly.
- **Detect:** `.log/build_launcher.log` now shows each retry attempt and wait time; if all retries are exhausted, the final `GithubApiError` names the HTTP code and attempt count.

### 34c. Workflow's "Assemble release folder" step references a folder that doesn't exist
- **Symptom:** once 34b stops blocking the dispatch, the Actions run itself would have failed at `Copy-Item -Recurse -Force "licenses" -Destination "$rel/licenses"` with "Cannot find path ... because it does not exist" — `licenses/` was referenced by this workflow step and by `manifest.json`'s `"license"` field, but never actually existed anywhere in the repo, and nothing in `check_required_files()` (verify_bundle.py) checked for it, so the 21/21-present PASS never caught it.
- **Cause:** a referenced-but-never-created file, the same class of bug the rest of this bundle has been careful to avoid elsewhere.
- **Pre-empt:** added `licenses/THIRD_PARTY_LICENSES.md` (Pillow + numpy's actual license text, pulled from the real installed packages, not retyped from memory); added it to `check_required_files()`'s required list so this specific gap can't silently reopen; made the copy step itself tolerant of a missing folder (creates an empty one and warns instead of failing the build) as defense-in-depth.
- **Detect:** `verify_bundle.py`'s required-files check now fails loudly if `licenses/THIRD_PARTY_LICENSES.md` is ever deleted again.

### 34d. `build.spec` was configured for one-folder mode; the assembly step only copies the bare .exe
- **Symptom:** not yet seen in an actual run (34b blocked every attempt so far) but would have surfaced as `bin/DOOM_IDLE.exe` failing to launch with a missing-DLL-style error on a real end-user machine, *after* a build that reported success — exactly the generic scenario items #29/#36 already anticipated, except this pass found the specific, already-present cause.
- **Cause:** `build.spec` had `exclude_binaries=True` + a `COLLECT()` step, which is PyInstaller *one-folder* mode: its real output is `dist/DOOM_IDLE/DOOM_IDLE.exe` plus a sibling `_internal/` folder (Python's runtime DLL, Tcl/Tk DLLs for tkinter, etc.) that the exe cannot run without. The workflow's "Assemble release folder" step only ever copied the bare `.exe`, leaving `_internal/` behind every time.
- **Pre-empt:** switched `build.spec` to one-file mode (no `exclude_binaries`, no `COLLECT()` — `a.binaries`/`a.datas` go straight into `EXE()`), so the build produces one truly standalone `dist/DOOM_IDLE.exe` with nothing else required alongside it; updated the workflow's copy step to the new output path. Slightly slower startup (one-file mode self-extracts to a temp dir each run) in exchange for never having this class of bug again — matches what `Launch.vbs`/the README already assumed: one `.exe`, nothing beside it.
- **Detect:** `build_local.cmd` (new) builds the same spec locally in seconds, so this is now checkable without waiting on a full Actions round-trip.

---

## RUNTIME (after the user has the .exe — applies once deliverable F exists; schema defined now)

### 35. .exe launches but no window appears
- **Symptom:** process visible in Task Manager, nothing on screen.
- **Cause:** a fullscreen mode targeting a display configuration that doesn't match the current monitor.
- **Pre-empt:** **BUNDLE_TODO** — windowed mode should be the default (master brief §11.5 allows toggling fullscreen, implying windowed is the safer default); LOG_SCHEMA.md requires `runtime.log` to record the chosen display mode and resolution at startup.
- **Detect:** `.log/runtime.log`.

### 36. .exe launches and immediately closes
- **Symptom:** a brief flash, no window.
- **Cause:** a missing bundled DLL, or the intentional hard-error-on-missing-asset behavior.
- **Pre-empt:** the hard-error behavior itself is correct and required (master brief §10.4) — the pre-empt here is specifically that the error gets **written to log before the process exits**, not just printed to a console window that closes before it can be read.
- **Detect:** `.log/runtime.log`.

### 37. Assets missing in final mode
- **Symptom:** hard error naming the missing asset ID (by design).
- **Cause:** an incomplete art commission, or a manifest/file mismatch.
- **Pre-empt:** already required by the master brief itself; `runtime.log` logs every asset load attempt (success and failure), so a missing-asset error is traceable to the exact ID and manifest entry.
- **Detect:** `.log/runtime.log`.

### 38. Assets missing in temp mode
- **Symptom:** the same hard-error behavior, unexpectedly, since temp mode should be self-sufficient.
- **Cause:** the `gen_temp_*.py` scripts were never run, or temp output was deleted after being committed.
- **Pre-empt:** temp assets are already committed to this repo (generated in deliverable G); if ever deleted, re-run the `gen_temp_*.py` scripts before launching in temp mode. Not wired into the Windows build workflow, because that workflow only builds the release (final-mode) `.exe`.
- **Detect:** `.log/runtime.log` names the missing ID.

### 39. .log/ folder deleted by user between runs
- **Symptom:** the next run has no history.
- **Cause:** user cleanup.
- **Pre-empt:** every entry point (`Launch.vbs` per the master brief, `build_launcher.pyw` now, the engine once built) checks for `.log/` and recreates it if missing, rather than failing to write.
- **Detect:** a freshly-recreated `.log/` containing only the current run is itself the signal.

### 40. .log/ folder is read-only
- **Symptom:** logging calls raise `PermissionError`.
- **Cause:** folder permissions, or a read-only network share.
- **Pre-empt:** `build_launcher.pyw`'s log-writing is now wrapped in its own try/except (see the updated file) that falls back to a message box instead of crashing the whole app over a logging failure; **BUNDLE_TODO** for the engine once F exists, same pattern.
- **Detect:** the message-box fallback is the detect mechanism when logging itself fails.

### 41. Screen resolution too small for the window
- **Symptom:** window partially off-screen or controls unreachable.
- **Cause:** a fixed window size larger than the display.
- **Pre-empt:** **BUNDLE_TODO** — the engine doesn't exist yet; when built, clamp the initial window size to the detected display's work area.
- **Detect:** `.log/runtime.log` should record detected resolution vs. requested window size.

### 42. Multi-monitor / DPI scaling issues
- **Symptom:** a blurry/incorrectly-scaled window, or it opens on the wrong monitor.
- **Cause:** Windows per-monitor DPI scaling not declared by the app manifest.
- **Pre-empt:** **BUNDLE_TODO** — the PyInstaller build (once F exists) should include a DPI-awareness manifest.
- **Detect:** `.log/runtime.log`.

### 43. Game runs at the wrong speed (tick not fixed)
- **Symptom:** patrol/animation speed varies by machine.
- **Cause:** frame-rate-dependent update logic instead of the required fixed 35Hz tick.
- **Pre-empt:** this is a core engine requirement (master brief §10.2) to get right **at build time in F**, not something a bundle-level fix can retrofit.
- **Detect:** LOG_SCHEMA.md specifies `runtime.log` records the actual measured tick rate alongside the target, once F exists.

---

**Total: 43 failure modes** (14 environment + 11 repo/git + 9 workflow + 9 runtime), exceeding the 25 minimum. Items marked **BUNDLE_TODO** are listed in full, with no silent drops, in `BUNDLE_TODO.md`.

**Update (this pass):** a real run hit #34b (not previously distinguished from
#34) and, in fixing it, surfaced two more real, previously-undetected bugs
(#34c, #34d) further down the same pipeline — i.e. ones that hadn't been
reached yet because #34b was blocking every attempt before them. None of
the original 43 were wrong, they just hadn't all been exercised by a real
run yet. 46 failure modes now (14 environment + 11 repo/git + 12 workflow +
9 runtime).
