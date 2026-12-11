#!/usr/bin/env python3
"""
verify_bundle.py — runs every check this environment can actually execute,
logs each to .log/verify_bundle.log, and prints a PASS/FAIL/NOT TESTED
summary. BUNDLE_VERIFICATION_REPORT.md is generated FROM this script's real
output — never hand-written to match what we'd like it to say.

What this can't check, ever, from here (no network, no Windows, no
tkinter): those are listed explicitly as NOT TESTED with a one-line reason,
never silently skipped.
"""
import os
import sys
import json
import glob
import py_compile
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from doomidle_log import append_log  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOG_PATH = os.path.join(ROOT, ".log", "verify_bundle.log")

RESULTS = []  # (name, status, detail)


def record(name, status, detail=""):
    RESULTS.append((name, status, detail))
    level = {"PASS": "INFO", "FAIL": "ERROR", "NOT TESTED": "WARN"}[status]
    append_log(LOG_PATH, level, "verify_bundle", f"{name}: {status} — {detail}")


def check_py_compile():
    py_files = glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True) + \
               glob.glob(os.path.join(ROOT, "**", "*.pyw"), recursive=True)
    failures = []
    for f in py_files:
        try:
            py_compile.compile(f, doraise=True)
        except py_compile.PyCompileError as e:
            failures.append((f, str(e)))
    if failures:
        record("py_compile (all .py/.pyw files)", "FAIL",
               f"{len(failures)}/{len(py_files)} failed: {failures[0]}")
    else:
        record("py_compile (all .py/.pyw files)", "PASS", f"{len(py_files)} files compiled cleanly")


def check_json_files():
    json_files = glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True)
    failures = []
    for f in json_files:
        try:
            with open(f) as fh:
                json.load(fh)
        except json.JSONDecodeError as e:
            failures.append((f, str(e)))
    if failures:
        record("json.load (all .json files)", "FAIL", f"{len(failures)}/{len(json_files)} failed: {failures[0]}")
    else:
        record("json.load (all .json files)", "PASS", f"{len(json_files)} files parsed cleanly")


def check_workflow_yaml():
    path = os.path.join(ROOT, ".github", "workflows", "build_windows_exe.yml")
    try:
        import yaml
    except ImportError:
        record("YAML parse (build_windows_exe.yml)", "NOT TESTED", "pyyaml not installed in this environment")
        return
    try:
        with open(path) as f:
            data = yaml.safe_load(f)
        assert "jobs" in data
        record("YAML parse (build_windows_exe.yml)", "PASS",
               "parses; note: PyYAML 1.1 reads the bare 'on:' key as boolean True — "
               "cosmetic quirk of generic YAML 1.1 parsers, not a GitHub Actions problem "
               "(GitHub's own parser handles 'on:' correctly, as does every published workflow)")
    except Exception as e:  # noqa: BLE001
        record("YAML parse (build_windows_exe.yml)", "FAIL", str(e))


def check_assembler_sweep():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        from assemble import assemble, to_jsonable
        from validate_assembly import validate
    except Exception as e:  # noqa: BLE001
        record("assemble.py + validate_assembly.py (20 seeds)", "FAIL", f"import error: {e}")
        return
    n_fail = 0
    detail_fails = []
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        for theme in ("farmer", "alien"):
            for seed in range(1, 11):
                j = to_jsonable(assemble(theme, seed))
                errs = validate(j)
                if errs:
                    n_fail += 1
                    detail_fails.append(f"{theme}/{seed}: {errs[0]}")
    finally:
        os.chdir(cwd)
    if n_fail:
        record("assemble.py + validate_assembly.py (20 seeds)", "FAIL",
               f"{20 - n_fail}/20 passed; first failure: {detail_fails[0]}")
    else:
        record("assemble.py + validate_assembly.py (20 seeds)", "PASS", "20/20 passed")


def check_validate_assets_selftest():
    script = os.path.join(ROOT, "tools", "validate_assets.py")
    result = subprocess.run([sys.executable, script, "--selftest"], capture_output=True, text=True)
    if result.returncode == 0:
        record("validate_assets.py --selftest", "PASS", result.stdout.strip().splitlines()[-1])
    else:
        record("validate_assets.py --selftest", "FAIL", result.stdout.strip() + result.stderr.strip())


def check_required_files():
    required = [
        "art_source/ART_BIBLE.md", "art_source/sprite_production_specs.md",
        "TEMP_ART_MODE.md", "assets/manifests/tag_vocabulary.json",
        "assets/manifests/misc_asset_tags.json", "requirements.txt",
        ".github/workflows/build_windows_exe.yml", "setup_and_build.pyw",
        "github_api.py", "build.spec", "Launch.vbs", "doom_idle/__main__.py",
        "manifest.json", ".gitignore", "docs/LOG_SCHEMA.md", "BUNDLE_REDTEAM.md",
        "install_and_log.py", "collect_logs.py", "tools/extract_all.py", "run_setup.cmd",
        "win_credential_store.py", "licenses/THIRD_PARTY_LICENSES.md",
    ]
    missing = [r for r in required if not os.path.exists(os.path.join(ROOT, r))]
    if missing:
        record("required files present", "FAIL", f"missing: {missing}")
    else:
        record("required files present", "PASS", f"{len(required)}/{len(required)} present")


def check_tkinter_main_thread_only():
    """Static heuristic for a real bug caught in actual Windows use: calling
    a tkinter dialog (messagebox/simpledialog) directly from the background
    worker thread corrupts the dialog's own visibility state (confirmed
    live: TclError 'window ... was deleted before its visibility changed').
    The fix pattern is always the same: every such call must be nested
    inside a closure passed to _call_on_main_thread, never directly in a
    method body that itself runs on the worker thread. This is a static
    heuristic (tkinter can't run at all in this sandbox, so it can't be a
    runtime proof) -- it flags any messagebox/simpledialog call that is
    NOT nested at least one closure deep."""
    import ast
    path = os.path.join(ROOT, "setup_and_build.pyw")
    if not os.path.exists(path):
        record("tkinter calls only from main thread (static check)", "NOT TESTED", "setup_and_build.pyw missing")
        return
    with open(path) as f:
        source = f.read()
    tree = ast.parse(source, filename=path)
    violations = []

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.depth = 0

        def visit_FunctionDef(self, node):
            self.depth += 1
            self.generic_visit(node)
            self.depth -= 1

        def visit_Lambda(self, node):
            self.depth += 1
            self.generic_visit(node)
            self.depth -= 1

        def visit_Call(self, node):
            if (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in ("messagebox", "simpledialog")):
                if self.depth < 2:
                    violations.append(node.lineno)
            self.generic_visit(node)

    Visitor().visit(tree)
    if violations:
        record("tkinter calls only from main thread (static check)", "FAIL",
               f"messagebox/simpledialog called directly from a method body (not nested in a closure "
               f"passed to _call_on_main_thread) at line(s): {violations}")
    else:
        record("tkinter calls only from main thread (static check)", "PASS",
               "every messagebox/simpledialog call is nested in a closure (safe to pass to "
               "_call_on_main_thread) -- static heuristic only, not a runtime proof")


def check_git_token_redaction():
    """Regression guard for a real incident: a token ended up in a message
    box, a log file, and a chat upload because run_git()'s failure path
    joined raw argv (including the token) into the raised exception. Proves
    behaviorally, with a real failing git invocation, that the token never
    appears in the resulting exception text -- not just a pattern match."""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    path = os.path.join(ROOT, "setup_and_build.pyw")
    if not os.path.exists(path):
        record("git error messages redact secrets (behavioral)", "NOT TESTED", "setup_and_build.pyw missing")
        return
    try:
        loader = SourceFileLoader("setup_and_build_under_test", path)
        spec = importlib.util.spec_from_loader("setup_and_build_under_test", loader)
        mod = importlib.util.module_from_spec(spec)
        # tkinter need not be real for this -- only run_git/_redact are exercised
        import types
        for name in ("tkinter", "tkinter.simpledialog", "tkinter.messagebox", "tkinter.scrolledtext"):
            if name not in sys.modules:
                stub = types.ModuleType(name)
                for attr in ("Tk", "StringVar", "Label", "Frame", "Button", "askstring",
                             "showerror", "showinfo", "ScrolledText"):
                    setattr(stub, attr, object)
                sys.modules[name] = stub
        loader.exec_module(mod)
        fake_token = "ghp_FAKETOKENFORVERIFYBUNDLEONLY00000"
        try:
            mod.run_git(["push", f"https://{fake_token}@example.invalid/x/y.git", "HEAD:main"],
                       "/tmp", secrets=[fake_token])
            record("git error messages redact secrets (behavioral)", "FAIL", "expected run_git to raise")
            return
        except RuntimeError as e:
            if fake_token in str(e):
                record("git error messages redact secrets (behavioral)", "FAIL",
                       f"TOKEN STILL PRESENT in exception text: {e}")
            else:
                record("git error messages redact secrets (behavioral)", "PASS",
                       "a real failing git call's exception does not contain the token")
    except Exception as e:  # noqa: BLE001
        record("git error messages redact secrets (behavioral)", "FAIL", f"test harness error: {e!r}")


def check_git_auth_scheme():
    path = os.path.join(ROOT, "setup_and_build.pyw")
    with open(path) as f:
        source = f.read()
    if "AUTHORIZATION: Bearer" in source:
        record("git push uses Basic auth, not Bearer", "FAIL",
               "found 'AUTHORIZATION: Bearer' -- GitHub's git-over-HTTPS rejects this "
               "with 'invalid credentials' (confirmed by a real run); must be Basic")
    elif "AUTHORIZATION: Basic" in source:
        record("git push uses Basic auth, not Bearer", "PASS", "uses Basic auth header for git push")
    else:
        record("git push uses Basic auth, not Bearer", "NOT TESTED", "no extraheader auth code found to check")


def check_credential_store_safe_noop():
    """win_credential_store must never raise on a non-Windows platform
    (this sandbox included) -- it should just report 'not available' so
    setup_and_build.pyw can fall back to asking every time, rather than
    crashing. This is testable here; actually persisting through Windows
    Credential Manager is not (see the NOT TESTED list)."""
    sys.path.insert(0, ROOT)
    try:
        import win_credential_store as wcs
        ok = (wcs.save_secret("VERIFY_BUNDLE_TEST", "x") is False
             and wcs.load_secret("VERIFY_BUNDLE_TEST") is None
             and wcs.delete_secret("VERIFY_BUNDLE_TEST") is False)
        if ok:
            record("credential store is a safe no-op off Windows", "PASS",
                   "save/load/delete all return False/None without raising on this non-Windows sandbox")
        else:
            record("credential store is a safe no-op off Windows", "FAIL",
                   "one of save/load/delete did not return the expected no-op value")
    except Exception as e:  # noqa: BLE001
        record("credential store is a safe no-op off Windows", "FAIL", f"raised instead of no-op: {e!r}")


def check_single_setup_script():
    """Regression guard for the exact UX complaint that caused the merge:
    there must be exactly one script the user runs before Launch.vbs, not
    a separate install step and build step run in sequence."""
    old_path = os.path.join(ROOT, "build_launcher.pyw")
    new_path = os.path.join(ROOT, "setup_and_build.pyw")
    if os.path.exists(old_path):
        record("single consolidated setup script", "FAIL",
               "build_launcher.pyw still exists alongside setup_and_build.pyw -- "
               "should have been merged and removed")
    elif not os.path.exists(new_path):
        record("single consolidated setup script", "FAIL", "setup_and_build.pyw is missing")
    else:
        record("single consolidated setup script", "PASS",
               "exactly one pre-launch script (setup_and_build.pyw); no separate install_and_log.py step required")


def check_launch_vbs_first_byte():
    """Regression guard for the exact bug caught during chunk-1 testing: a
    raw-string escaping slip put a literal backslash as the first byte of
    Launch.vbs, which VBScript would have choked on as its first statement."""
    path = os.path.join(ROOT, "Launch.vbs")
    if not os.path.exists(path):
        record("Launch.vbs starts with a valid VBScript token", "FAIL", "file missing")
        return
    with open(path, "r", encoding="utf-8") as f:
        first_char = f.read(1)
    if first_char == "'":
        record("Launch.vbs starts with a valid VBScript token", "PASS",
               "starts with ' (comment marker), as expected")
    else:
        record("Launch.vbs starts with a valid VBScript token", "FAIL",
               f"starts with {first_char!r} instead of ' — this is exactly the bug caught in chunk 1")


def check_build_spec_syntax():
    path = os.path.join(ROOT, "build.spec")
    try:
        with open(path) as f:
            compile(f.read(), path, "exec")
        record("build.spec (Python syntax)", "PASS", "valid Python (PyInstaller execs this directly)")
    except SyntaxError as e:
        record("build.spec (Python syntax)", "FAIL", str(e))


def check_enemy_png_counts():
    import re
    enemy_dir = os.path.join(ROOT, "assets", "_temp", "sprites", "enemies")
    frame_pattern = re.compile(r"_v0[1-8]_f[12]\.png$")
    pngs = [p for p in glob.glob(os.path.join(enemy_dir, "*.png")) if frame_pattern.search(p)]
    if len(pngs) == 128:
        record("temp enemy/weapon-layer PNG count", "PASS", "128/128")
    else:
        record("temp enemy/weapon-layer PNG count", "FAIL", f"found {len(pngs)}, expected 128")


def untestable_here():
    for name, reason in [
        ("tkinter GUI actually opening/running", "tkinter is not installed in this sandbox at all"),
        ("git push to a real GitHub repo", "no network access in this sandbox"),
        ("GitHub API calls (dispatch/poll/download)", "no network access in this sandbox"),
        ("GitHub Actions run (the Windows build itself)", "no network, no Windows runner available here"),
        ("PyInstaller producing a real .exe", "no Windows in this sandbox"),
        (".exe launching on Windows", "no Windows in this sandbox"),
        ("Launch.vbs executing", "no Windows Script Host in this sandbox — the file itself exists and its "
                                "first-byte/syntax are checked above, but actually running it needs Windows"),
        ("Windows Defender/SmartScreen behavior", "no Windows in this sandbox"),
        ("Windows Credential Manager actually persisting the token across runs",
         "no Windows in this sandbox -- the module's no-op safety IS tested above, "
         "but the real CredWriteW/CredReadW round-trip can't be"),
        ("The new pre-flight permission check against a real token/repo",
         "no network access in this sandbox"),
    ]:
        record(name, "NOT TESTED", reason)


def main():
    append_log(LOG_PATH, "INFO", "verify_bundle", "=== verify_bundle run starting ===")
    check_py_compile()
    check_json_files()
    check_workflow_yaml()
    check_assembler_sweep()
    check_validate_assets_selftest()
    check_required_files()
    check_tkinter_main_thread_only()
    check_git_token_redaction()
    check_git_auth_scheme()
    check_credential_store_safe_noop()
    check_single_setup_script()
    check_launch_vbs_first_byte()
    check_build_spec_syntax()
    check_enemy_png_counts()
    untestable_here()

    n_pass = sum(1 for _, s, _ in RESULTS if s == "PASS")
    n_fail = sum(1 for _, s, _ in RESULTS if s == "FAIL")
    n_nt = sum(1 for _, s, _ in RESULTS if s == "NOT TESTED")

    print(f"{'CHECK':55} {'RESULT'}")
    for name, status, detail in RESULTS:
        print(f"{name:55} {status}")
        if detail:
            print(f"    {detail}")
    print()
    print(f"TOTAL: {len(RESULTS)} checks — {n_pass} PASS, {n_fail} FAIL, {n_nt} NOT TESTED")
    append_log(LOG_PATH, "INFO", "verify_bundle",
              f"=== run complete: {n_pass} PASS, {n_fail} FAIL, {n_nt} NOT TESTED ===")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
