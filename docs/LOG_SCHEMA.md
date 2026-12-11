# DOOM IDLE — Log Schema

One format, used by every entry point. No exceptions.

```
[YYYY-MM-DDTHH:MM:SSZ] [LEVEL] [COMPONENT] message
```

- Timestamp: UTC, ISO 8601, trailing `Z`.
- `LEVEL`: `DEBUG` | `INFO` | `WARN` | `ERROR` | `FATAL`.
- `COMPONENT`: `extract` | `install` | `build_launcher` | `github_api` |
  `workflow_step` | `verify_bundle` | `Launch.vbs` | `runtime`.

## Files and who writes them

| File | Written by | Status |
|---|---|---|
| `.log/extract.log` | `extract_all.py` | **implemented, run below** |
| `.log/install.log` | `setup_and_build.pyw`'s dependency-install step (also `install_and_log.py` standalone, optional) | **implemented, run below** |
| `.log/build_launcher.log` | `setup_and_build.pyw` (merged install + GitHub build trigger, formerly two separate scripts) | **implemented** (GUI untestable here — no tkinter in this sandbox) |
| `.log/github_build.log` | `setup_and_build.pyw` | **implemented**, real network calls untestable here |
| `.log/verify_bundle.log` | `verify_bundle.py` | **implemented, run below** |
| `.log/workflow_runner.log` | the Actions workflow itself (teed, then uploaded as a second artifact `DOOM_IDLE_build_logs`) | **implemented**, untestable here (needs a real Actions run) |
| `.log/launcher.log` | `Launch.vbs` | **implemented** (a real user run confirmed it correctly logs a missing-exe FATAL; untestable *here*, no WSH in this sandbox) |
| `.log/runtime.log` | the app (currently the chunk-1 stub; schema holds unchanged once the real engine replaces it) | **implemented for the stub** |

`.log/.keep` ships in the bundle so the folder survives `.gitignore` and ZIP
packing even before anything has written to it.

## runtime.log fields (for when F lands)

At startup, `INFO` lines for: exe path, working directory, `--art` flag
value, `--seed` value (if any), config file loaded from, display mode and
resolution chosen, measured vs. target tick rate. One `INFO` or `ERROR` line
per asset load attempt, naming the asset ID. Rotates to `runtime.log.1` past
5 MB.

## launcher.log fields (for when F lands)

Every `MsgBox` shown to the user is logged **before** it's shown, so the log
still has it even if the user closes the dialog without reading it (master
brief §12.2 already requires this file to exist; this schema is what it
conforms to going forward).
