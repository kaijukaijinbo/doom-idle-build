# DOOM IDLE

A self-running first-person idle scene: a classic 2.5D software-rendered
camera patrols two themed environments (a rural horror farm, a bright
sci-fi spaceship) on its own, for use as a Twitch/OBS scene or standalone
app. Full spec in the project's master instruction document.

## Project status

- **Art bible, sprite production specs, temp-art mode, tag vocabulary,
  cluster catalog + seeded assembler/validator (20/20 real seeds pass),
  atlas builder, final textures/decals/simple-props, English bitmap font,
  alien glyph atlas, and 128 per-sprite generation prompts** are complete
  — see `art_source/`, `assets/`, `maps/clusters/`, `tools/`.
- **The GitHub-Actions build pipeline is proven end-to-end** with a stub
  app (`doom_idle/__main__.py` currently just confirms "BUILD VERIFIED").
  The real engine replaces that stub next.
- **The real 2.5D engine itself is not yet written.**

## Building it — 2 files, in order

1. **`run_setup.cmd`** — double-click this, not `setup_and_build.pyw`
   directly. If `.pyw` files aren't correctly associated with `pythonw.exe`
   on your system, double-clicking the `.pyw` file itself silently does
   nothing (a real, confirmed failure mode — if it only ran for you from
   inside an IDE, this was why). `run_setup.cmd` finds a Python interpreter
   directly and bypasses that association problem entirely. It installs
   dependencies, then asks for
   a GitHub Personal Access Token (classic, scopes `repo` + `workflow`)
   and an `owner/repo`, pushes this project, triggers a Windows build on
   GitHub Actions, waits for it, and extracts the result directly into
   this same folder — so step 2 is already in place afterward.
2. **`Launch.vbs`** — double-click it. `bin/DOOM_IDLE.exe` is now there.

Your GitHub token is saved after the first successful run via **Windows
Credential Manager** — not a file in this folder, so it can't end up in a
git commit or a zip by accident. You won't be asked again unless you click
**"Forget saved login"** in the setup window. Before pushing, the tool also
asks GitHub directly who the token authenticates as and whether it actually
has push access to the target repo, so a permissions problem is reported
specifically rather than as a generic git error.

That's the whole flow. `install_and_log.py` still exists as a standalone
diagnostic if you ever want to re-run just the dependency-install step in
isolation, but it's not part of the normal path anymore.

### Fast local iteration (no GitHub involved)

**`build_local.cmd`** builds `bin/DOOM_IDLE.exe` directly on this machine —
no token, no push, no Actions run, no network round-trip. Seconds instead of
minutes, and PyInstaller's own output prints straight to the console window
instead of being buried in a remote log. Use this while developing; still
do a `run_setup.cmd` build before shipping to someone else, since that one
builds on a clean GitHub-hosted runner rather than whatever happens to be
installed on this machine — the thing that actually matters for
reproducibility.

See `BUNDLE_REDTEAM.md` for the 43 ways this flow can fail and what's done
about each, and `BUNDLE_VERIFICATION_REPORT.md` for exactly what's been
checked vs. not.

## If something fails

Everything needed is in `.log/`:

| File | Contents |
|---|---|
| `.log/extract.log` | What was written when a bundle was extracted |
| `.log/install.log` | pip's exact output |
| `.log/build_launcher.log` | Everything `setup_and_build.pyw` did (install + push + trigger + download), crash traceback included |
| `.log/github_build.log` | The failed Actions job's log, on a remote build failure |
| `.log/launcher.log` | What `Launch.vbs` did |
| `.log/runtime.log` | What the app itself did after launching |

Walk `docs/FIRST_RUN_DEBUGGING.md` in order. For a bug report, run
`python collect_logs.py` and attach the resulting zip.

## Repository layout

```
art_source/        art bible, sprite production specs, generation prompts
assets/            manifests, textures, decals, props, fonts, temp art (_temp/)
maps/clusters/     the 36-cluster catalog + room archetype budgets
tools/             assemble.py, validate_assembly.py, build_atlases.py,
                   gen_*.py generators, verify_bundle.py
doom_idle/         the engine (currently a stub)
docs/              log schema, first-run debugging guide
setup_and_build.pyw the one script you run first (install + GitHub build trigger, no console, GUI)
build_local.cmd     optional: build bin/DOOM_IDLE.exe on this machine directly, skipping GitHub entirely
github_api.py       its GitHub REST API helper (retries transient 5xx/network errors automatically)
licenses/           third-party license texts for requirements.txt's dependencies
Launch.vbs          the end-user launcher (no console)
```
