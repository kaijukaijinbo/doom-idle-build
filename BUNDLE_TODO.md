# BUNDLE_TODO.md

Every item BUNDLE_REDTEAM.md marked **BUNDLE_TODO** instead of pre-empted,
collected here so none are silently dropped.

1. **PyInstaller hidden imports for the real engine** (item 28). The chunk-1
   stub's `build.spec` only needs `tkinter`/`tkinter.ttk`. When the real
   engine (chunk 3) is written, audit its dynamic imports and add them to
   `hiddenimports` explicitly — PyInstaller's static analysis misses those.

2. **Engine startup crash handling** (item 29). The pattern is already
   established in `doom_idle/__main__.py` (try/except around `main()`
   writing to `.log/runtime.log` before exiting) — chunk 3 just needs to
   preserve it as real content replaces the stub, not invent it fresh.

3. **Window size vs. display size** (item 41) and **DPI awareness** (item
   42). Not addressed — the stub's fixed 320×200 window is too small to
   realistically hit either problem. Real risk starts once the actual
   320×200-internal-but-scaled-up game window exists in chunk 3: clamp
   initial size to the display's work area, and add a DPI-awareness
   manifest to the PyInstaller build.

4. **Artifact size** (item 32). Currently a non-issue — the artifact is one
   bundled `.exe`, regardless of source asset count. Worth re-checking once
   the 128 final creature PNGs (full detail, not temp placeholders) are
   committed, in case total repo/checkout size becomes relevant to build
   time (not artifact size directly).

5. **Temp-mode asset regeneration isn't a workflow step.** The committed
   temp assets (deliverable G) are static; if they're ever deleted locally,
   re-run `tools/gen_temp_*.py` yourself. The Windows build workflow only
   builds the release (final-mode) `.exe` and has no reason to regenerate
   temp art.

6. **Windows Defender/SmartScreen and antivirus false-positives** (items 8,
   9). Not fixable without paid code-signing, which is out of scope for a
   hobby project. Documented in `docs/FIRST_RUN_DEBUGGING.md` as an expected
   step, not a bug.

7. **This tool force-pushes `main`.** Fine for a dedicated, otherwise-empty
   build repo (the intended use); unsuitable for a shared/collaborative
   repo with other history worth keeping. Documented, not changed — the
   force-push is what keeps the automation simple and idempotent.
