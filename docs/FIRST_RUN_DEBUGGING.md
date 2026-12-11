# First-Run Debugging

Work through these in order. Each step names the exact log file and what to
look for in it.

1. **Before running anything:** read `BUNDLE_VERIFICATION_REPORT.md`. It
   tells you what was actually checked and what wasn't — know what to
   expect before you invest time in `pip install`.

2. **If extraction fails or looks incomplete:** check `.log/extract.log`.
   It lists every file written with its byte count, plus any path-length or
   size-mismatch warnings (the latter usually means a OneDrive "cloud-only"
   placeholder file — move the project out of a synced folder and retry).

3. **If `setup_and_build.pyw`'s dependency-install step fails:** check
   `.log/install.log` for the exact package and error — it's written by the
   same step inside `setup_and_build.pyw`, not a separate script anymore.
   A connection-timeout entry means no internet, or a proxy blocking
   `pypi.org`. (`install_and_log.py` still exists if you want to re-run
   just this step in isolation, but it's optional.)

4. **If `setup_and_build.pyw` fails before any window opens:** check
   `.log/build_launcher.log` — the traceback is written there even if the
   window never appeared. Common causes already logged distinctly:
   - Python version too old (needs 3.10+)
   - tkinter not installed (reinstall Python from python.org with the
     tcl/tk option checked — this is not a pip-installable package)
   - git not found on PATH
   - a GitHub token missing the `repo` or `workflow` scope (the log quotes
     GitHub's exact rejection message)

5. **If the window opens but errors out before the build starts, on
   "Checking token and repository...":** this is the pre-flight check, and
   it names the problem directly rather than making you guess from a git
   error:
   - "Could not authenticate with this token at all" — it's expired,
     revoked, or mistyped. Click **"Forget saved login"**, then run again
     and enter a fresh token.
   - "does NOT have push access to owner/repo" — the token is valid but
     isn't authorized for *this* repo. The message lists the three likely
     causes (fine-grained token not scoped to this repo, classic token
     missing the `repo` scope, or org SSO authorization needed) — check
     each in order. "Forget saved login" to switch tokens.
   - Already have a saved login but need to use a different one (different
     account, different repo)? Click **"Forget saved login"** rather than
     editing anything by hand — nothing is stored in a file to edit.

6. **If it times out waiting for the dispatched run to appear:** the
   push succeeded and the dispatch was accepted, but no run showed up
   within the polling window (90s). The error message tells you which of
   two situations it is: if it found other runs for the repo, the run is
   probably just slow to register — check the Actions tab link in the
   message directly, it may already be running. If it found no runs at
   all, Actions may be disabled for this specific repository — check
   `owner/repo -> Settings -> Actions -> General` and make sure it isn't
   set to "Disable actions".

7. **If the GUI opens but the actual GitHub Actions build fails:** the
   window shows the last 30 lines; the full log is `.log/github_build.log`.
   The run's GitHub page (linked in the log) has the complete Actions
   output too.

8. **If the artifact downloads but `Launch.vbs` does nothing:** check
   `.log/launcher.log` first — every step is logged there before any
   message box is shown, so it has the answer even if you closed a dialog
   without reading it. Common causes:
   - Windows Script Host disabled by group policy — no log at all is
     itself the signature of this; run `bin\DOOM_IDLE.exe` directly instead
   - `bin/DOOM_IDLE.exe` missing — extraction or the build itself failed
   - Antivirus quarantined the `.exe` right after it was written — check
     Windows Security → Protection History

9. **If the `.exe` launches and immediately exits:** check `.log/runtime.log`
   — every asset load and error is recorded there. An empty file means it
   crashed before logging even initialized; run it from a console
   (`bin\DOOM_IDLE.exe` from `cmd.exe`, not double-clicked) to see stderr
   directly.

10. **Final fallback, for a bug report:** `python collect_logs.py` zips the
   entire `.log/` folder plus version and system info into one file.
   Attach that.
