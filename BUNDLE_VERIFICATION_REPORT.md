# BUNDLE_VERIFICATION_REPORT.md

Generated from an actual run of `tools/verify_bundle.py` (full output in
`.log/verify_bundle.log`). Read this before running anything — it tells you
exactly what state the project is in.

**Summary: 24 checks — 14 PASS, 0 FAIL, 10 NOT TESTED.**

**Latest update:** two different real tokens (classic and fine-grained) both
failed push with an identical, uninformative "Permission ... denied" 403
from git itself. Rather than guess a third time, added a pre-flight check
that asks GitHub directly (`GET /user`, `GET /repos/{owner}/{repo}`) which
account the token authenticates as and whether it actually has push access
*before* attempting the push — turning a generic git error into a specific
diagnosis. Also added saved-login support via Windows Credential Manager
(never a file in the project folder) since re-entering a token on every run
was the explicit complaint; a "Forget saved login" button clears it.

**Latest update — a real, serious incident:** a live GitHub token ended up
exposed in a message box (screenshotted), a log file, and a chat upload,
because `run_git()`'s failure path joined raw argv — including the token —
into the exception text. Separately, the push itself was failing with
"invalid credentials": GitHub's git-over-HTTPS rejects a raw `Bearer` token
(unlike `api.github.com`, which accepts it) and expects Basic auth instead.
Both fixed — token now passed via a subprocess environment variable (not
argv, not `.git/config`), auth switched to Basic, and every error-message
path redacts any provided secret before it can be logged, displayed, or
raised. Also added `run_setup.cmd`, since the double-click failure
(working only from an IDE) pointed at a broken `.pyw` file association —
the `.cmd` bypasses that by invoking the interpreter directly.

Updated twice since the first version: after merging `build_launcher.pyw` +
`install_and_log.py` into one `setup_and_build.pyw` (check #10), and after a
real Windows run surfaced an actual crash — `simpledialog.askstring()` was
being called from the background worker thread instead of Tk's main thread,
raising `TclError: window ".!_querystring" was deleted before its visibility
changed`. Fixed with a generic `_call_on_main_thread()` helper, and a static
check (#11) added that's confirmed to actually catch the bug: it was run
against a throwaway copy with the exact original pattern reintroduced, and
it failed correctly, then passed again on the real fixed file.

## PASS (command + result)

| # | Check | Command | Result |
|---|---|---|---|
| 1 | `py_compile` on every `.py`/`.pyw` file | `python tools/verify_bundle.py` | 26 files compiled cleanly |
| 2 | `json.load` on every `.json` file | same | 55 files parsed cleanly |
| 3 | YAML parse of `build_windows_exe.yml` | same | parses; see note below on PyYAML's `on:` quirk |
| 4 | `assemble.py` + `validate_assembly.py`, 10 seeds × 2 themes | same | 20/20 passed |
| 5 | `validate_assets.py --selftest` | `python tools/validate_assets.py --selftest` | all 5 injected defects caught, clean set passes |
| 6 | Required files present | same | 19/19 |
| 7 | `Launch.vbs` starts with a valid VBScript token | same | starts with `'`, the comment marker — this is a regression guard for a real bug caught during chunk-1 testing (see below) |
| 8 | `build.spec` is syntactically valid Python | same | compiles |
| 9 | Temp enemy/weapon-layer PNG count | same | 128/128 |
| 10 | Single consolidated setup script | same | `setup_and_build.pyw` exists, `build_launcher.pyw` does not — exactly one script to run before `Launch.vbs`, not two in a specific order |
| 11 | tkinter calls only from main thread (static) | same | every `messagebox`/`simpledialog` call is nested in a closure passed to `_call_on_main_thread` — a heuristic, not a runtime proof, but verified to actually catch the real bug when deliberately reintroduced into a throwaway copy |
| 12 | git error messages redact secrets (behavioral) | same | a real failing `git push` with a fake token embedded is run; the resulting exception text is checked to not contain it — this is a behavioral proof, not a pattern match |
| 13 | git push uses Basic auth, not Bearer | same | confirms the fixed auth scheme is present in source; guards against regressing to the scheme that failed with "invalid credentials" on a real run |
| 20/21 | required files / single setup script | same | now also checks for `run_setup.cmd` |

**Note on check 3:** a generic YAML 1.1 parser (PyYAML, used by this very
check) reads the bare `on:` key in the workflow as the boolean `True`, not
the string `"on"` — a well-known YAML 1.1 quirk, not a bug in the workflow.
GitHub's own Actions parser handles `on:` correctly, as does every published
workflow using this exact, standard syntax.

**Bug caught and fixed during this session, not just checked after the
fact:** the first version of `Launch.vbs` had a stray literal `\` as its
first byte (a Python raw-string escaping artifact on my end while embedding
it in `extract_doom_idle.py`). VBScript would have failed on that as its
first statement. Found it by actually inspecting the generated output,
fixed the source, regenerated, and added check #7 above specifically so
this exact regression can never silently reappear.

## NOT TESTED (exact reason, every one requires Windows and/or network this sandbox doesn't have)

| Item | Why | What you run to test it |
|---|---|---|
| `setup_and_build.pyw`'s GUI actually opening | tkinter isn't installed in this sandbox at all | `python setup_and_build.pyw` |
| git push to a real GitHub repo | no network access here | click "Build now" in the GUI |
| GitHub API calls (dispatch/poll/download) | no network access here | same |
| The GitHub Actions run itself (the Windows build) | no network, no Windows runner here | same |
| PyInstaller producing a real `.exe` | no Windows here | happens inside the Actions run |
| The `.exe` launching on Windows | no Windows here | after downloading the build artifact |
| `Launch.vbs` actually executing | no Windows Script Host here (the file's syntax is checked above; running it needs Windows) | double-click `Launch.vbs` |
| Windows Defender/SmartScreen behavior | no Windows here | happens on first run of the downloaded `.exe` |

Nothing above is silently skipped — each has a reason and an exact next
step. If this report ever says PASS for something that should say NOT
TESTED, that's a bug in `verify_bundle.py` worth reporting.
