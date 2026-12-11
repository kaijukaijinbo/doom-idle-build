#!/usr/bin/env pythonw
"""
setup_and_build.pyw -- THE ONE SCRIPT YOU RUN FIRST.

Installs dependencies, then asks for a GitHub token + repo, pushes this
project, triggers the Windows build on GitHub Actions, waits for it, and
extracts the result directly into this same folder -- so that afterward,
Launch.vbs (the ONLY other file you ever need to run) just works, with no
subfolder to go hunting through.

    1. python setup_and_build.pyw   (or double-click it)
    2. double-click Launch.vbs

That's it. Everything else (dependency install, GitHub push, triggering
and waiting for the remote Windows build, downloading the artifact) is
one sequence inside this one window -- no separate scripts to run in a
particular order.
"""
import os
import sys
import datetime
import traceback
import subprocess
import threading
import zipfile

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(PROJECT_ROOT, ".log")
LOG_PATH = os.path.join(LOG_DIR, "build_launcher.log")
WORKFLOW_FILE = "build_windows_exe.yml"
CRED_TARGET = "DOOM_IDLE_SETUP_GITHUB"  # visible under this name in Windows' own Credential Manager UI too
BRANCH = "main"


def _ts():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def file_log(level, component, message):
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{_ts()}] [{level}] [{component}] {message}\n")
    except OSError:
        pass  # logging must never be why this crashes


try:
    import tkinter as tk
    from tkinter import simpledialog, messagebox, scrolledtext
    TK_OK = True
except ImportError as e:
    TK_OK = False
    file_log("FATAL", "build_launcher", f"tkinter import failed: {e!r} -- tkinter ships with the standard "
                                        "python.org Windows installer; if missing, reinstall Python with "
                                        "the tcl/tk option checked (pip cannot install it).")

sys.path.insert(0, PROJECT_ROOT)
import win_credential_store as cred_store  # noqa: E402


def _redact(text, secrets):
    for s in secrets or ():
        if s:
            text = text.replace(s, "***REDACTED***")
    return text


def run_git(args, cwd, env=None, secrets=None):
    """secrets: any strings (tokens, encoded headers) that must never appear
    in a raised exception, log line, or dialog -- real-world use confirmed
    this matters: an earlier version put the raw token into this exact
    failure path, and it ended up in a message box, a log file, and a
    chat upload. Every value in `secrets` is redacted from BOTH the
    displayed command and git's stdout/stderr before anything is raised."""
    run_env = os.environ.copy()
    if env:
        run_env.update(env)
    result = subprocess.run(["git"] + args, cwd=cwd, env=run_env, capture_output=True, text=True)
    if result.returncode != 0:
        shown_args = _redact(" ".join(args), secrets)
        shown_out = _redact(result.stdout, secrets)
        shown_err = _redact(result.stderr, secrets)
        raise RuntimeError(f"git {shown_args} failed:\n{shown_out}\n{shown_err}")
    return result.stdout


class App:
    def __init__(self, root):
        self.root = root
        root.title("DOOM IDLE -- Setup & Build")
        root.geometry("620x440")
        self.text = scrolledtext.ScrolledText(root, state="disabled", wrap="word", font=("Consolas", 9))
        self.text.pack(fill="both", expand=True, padx=8, pady=8)
        self.status_var = tk.StringVar(value="Starting...")
        tk.Label(root, textvariable=self.status_var, anchor="w").pack(fill="x", padx=8)
        btns = tk.Frame(root)
        btns.pack(fill="x", padx=8, pady=8)
        self.start_btn = tk.Button(btns, text="Retry", command=self.start, state="disabled")
        self.start_btn.pack(side="left")
        tk.Button(btns, text="Forget saved login", command=self.forget_saved_login).pack(side="left", padx=(8, 0))
        tk.Button(btns, text="Quit", command=root.destroy).pack(side="right")
        self.token = None
        self.owner = None
        self.repo = None
        root.after(300, self.start)  # auto-start -- no button needed for the normal path

    def log(self, msg):
        file_log("INFO", "build_launcher", msg)

        def _write():
            self.text.configure(state="normal")
            self.text.insert("end", msg + "\n")
            self.text.see("end")
            self.text.configure(state="disabled")
        self.root.after(0, _write)

    def status(self, msg):
        file_log("INFO", "build_launcher", f"status: {msg}")
        self.root.after(0, lambda: self.status_var.set(msg))

    def _call_on_main_thread(self, func):
        """Runs func() on the Tk main thread (the one running mainloop())
        and blocks the calling thread until it's done, returning func()'s
        result or re-raising its exception. Required for ANY tkinter call
        -- dialogs, message boxes, widget updates -- made from the
        background worker thread: tkinter widgets (including a dialog
        created by simpledialog.askstring) are only safe to touch from
        their owning thread. A real run confirmed this isn't theoretical:
        calling simpledialog.askstring() directly from the worker thread
        raised TclError("window ... was deleted before its visibility
        changed"). self.log()/self.status() already did this correctly
        via root.after(); this generalizes the same fix to every dialog."""
        result_box = {}
        done = threading.Event()

        def _wrapper():
            try:
                result_box["value"] = func()
            except Exception as e:  # noqa: BLE001
                result_box["error"] = e
            finally:
                done.set()

        self.root.after(0, _wrapper)
        done.wait()
        if "error" in result_box:
            raise result_box["error"]
        return result_box.get("value")

    def start(self):
        self.start_btn.config(state="disabled")
        threading.Thread(target=self._run_safely, daemon=True).start()

    def _run_safely(self):
        try:
            self.run()
        except Exception as e:  # noqa: BLE001
            file_log("ERROR", "build_launcher", f"{e!r}\n{traceback.format_exc()}")
            self.log(f"Error: {e}")
            self.status("Error -- see .log/build_launcher.log")
            self._call_on_main_thread(lambda: messagebox.showerror("DOOM IDLE Setup", str(e)))
        finally:
            self.token = None
            self.root.after(0, lambda: self.start_btn.config(state="normal"))

    # --- step 1: dependencies -------------------------------------------

    def ensure_dependencies(self):
        install_log = os.path.join(LOG_DIR, "install.log")

        def log_install(level, message):
            file_log(level, "install", message)
            self.log(message)

        reqs = os.path.join(PROJECT_ROOT, "requirements.txt")
        if not os.path.exists(reqs):
            self.log("No requirements.txt found -- skipping dependency install.")
            return

        self.status("Checking pip...")
        r = subprocess.run([sys.executable, "-m", "ensurepip", "--upgrade"], capture_output=True, text=True)
        for line in (r.stdout + r.stderr).splitlines():
            log_install("INFO" if r.returncode == 0 else "WARN", line)
        if r.returncode != 0:
            self.log("ensurepip failed or pip already present -- continuing.")

        self.status("Installing dependencies (Pillow, numpy)...")
        try:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "--timeout", "15", "-r", reqs],
                               capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            log_install("ERROR", "pip install timed out after 120s -- likely no network or a proxy block")
            raise RuntimeError(f"Dependency install timed out. See {install_log}")
        for line in (r.stdout + r.stderr).splitlines():
            log_install("INFO" if r.returncode == 0 else "ERROR", line)
        if r.returncode != 0:
            raise RuntimeError(f"Dependency install failed. See {install_log} for the exact package/error.")
        self.log("Dependencies installed.")

    # --- step 2: credentials ---------------------------------------------

    def forget_saved_login(self):
        def _do():
            if cred_store.delete_secret(CRED_TARGET):
                messagebox.showinfo("DOOM IDLE Setup", "Saved login forgotten. Next run will ask again.")
            else:
                messagebox.showinfo("DOOM IDLE Setup", "No saved login found (or not on Windows).")
        self._call_on_main_thread(_do)
        file_log("INFO", "build_launcher", "user requested: forget saved login")

    def ask_credentials(self):
        import json
        saved_raw = cred_store.load_secret(CRED_TARGET)
        if saved_raw:
            try:
                saved = json.loads(saved_raw)
                self.token = saved["token"]
                self.owner, self.repo = saved["owner_repo"].split("/", 1)
                self.log(f"Using saved login for {self.owner}/{self.repo} "
                         "(Windows Credential Manager -- use 'Forget saved login' to clear it).")
                return True
            except (ValueError, KeyError):
                pass  # fall through to asking, saved value was malformed somehow

        def _do():
            token = simpledialog.askstring(
                "GitHub token",
                "Paste a GitHub Personal Access Token (classic) with 'repo' and 'workflow' scopes.\n"
                "Saved afterward in Windows Credential Manager so you won't be asked again -- "
                "never written to a file in this project, never logged.",
                show="*", parent=self.root)
            if not token:
                return None
            owner_repo = simpledialog.askstring(
                "Repository",
                "owner/repo to build in, e.g. yourname/doom-idle-build\n"
                "(created automatically as PRIVATE if it doesn't exist).",
                parent=self.root)
            if not owner_repo or "/" not in owner_repo:
                messagebox.showerror("DOOM IDLE Setup", "Expected the form owner/repo.")
                return None
            return token, owner_repo

        result = self._call_on_main_thread(_do)
        if result is None:
            return False
        token, owner_repo = result
        self.token = token
        self.owner, self.repo = owner_repo.split("/", 1)
        if cred_store.save_secret(CRED_TARGET, json.dumps({"token": token, "owner_repo": owner_repo})):
            self.log("Saved this login to Windows Credential Manager for next time.")
        else:
            self.log("Could not save to Windows Credential Manager (not on Windows, or the API call "
                     "failed) -- you'll be asked again next run. Nothing was written to a file.")
        return True

    # --- step 3: push ------------------------------------------------------

    def git_push(self):
        root = PROJECT_ROOT
        if not os.path.isdir(os.path.join(root, ".git")):
            self.log("No local git repo yet -- running git init.")
            run_git(["init"], root)
        run_git(["checkout", "-B", BRANCH], root)
        run_git(["add", "-A"], root)
        try:
            run_git(["commit", "-m", "Automated build push"], root)
        except RuntimeError as e:
            if "Please tell me who you are" in str(e):
                self.log("No git identity configured -- setting a local (repo-only) placeholder identity.")
                run_git(["config", "user.email", "build-launcher@local"], root)
                run_git(["config", "user.name", "DOOM IDLE Build Launcher"], root)
                run_git(["commit", "-m", "Automated build push"], root)
            elif "nothing to commit" in str(e):
                self.log("No file changes since the last push.")
            else:
                raise

        remote_url = f"https://github.com/{self.owner}/{self.repo}.git"
        try:
            run_git(["remote", "remove", "origin"], root)
        except RuntimeError:
            pass
        run_git(["remote", "add", "origin", remote_url], root)

        self.log("Pushing to GitHub (token passed via an environment variable to this one subprocess -- "
                 "kept out of .git/config AND out of the command line/argv, not just the former).")
        # GitHub's git-over-HTTPS wants Basic auth (token as username or
        # password), NOT a raw Bearer token -- Bearer is what api.github.com
        # accepts for REST calls, but git push/fetch over github.com itself
        # rejects it with exactly "invalid credentials", confirmed by a real
        # run. "x-access-token" as the username is GitHub's own convention;
        # any non-empty username works, the PAT is what's actually checked.
        import base64
        basic = base64.b64encode(f"x-access-token:{self.token}".encode()).decode()
        auth_header_value = f"AUTHORIZATION: Basic {basic}"
        env_var_name = "DOOM_IDLE_GIT_AUTH_HEADER"
        try:
            run_git([f"--config-env=http.extraheader={env_var_name}",
                    "push", "--force", "origin", f"HEAD:{BRANCH}"],
                   root, env={env_var_name: auth_header_value},
                   secrets=[self.token, auth_header_value, basic])
        except RuntimeError as e:
            if "workflow" in str(e) and "scope" in str(e):
                raise RuntimeError(
                    "Push rejected: your token is missing the 'workflow' scope, which GitHub requires "
                    "specifically to create/update files under .github/workflows/. Generate a new "
                    "classic token with both 'repo' and 'workflow' scopes checked.") from None
            raise
        self.log("Push complete.")

    # --- the whole sequence ------------------------------------------------

    def run(self):
        self.status("Installing dependencies...")
        self.ensure_dependencies()

        if not self.ask_credentials():
            self.status("Cancelled")
            return

        import github_api
        from github_api import (repo_exists, create_repo, trigger_workflow,
                                find_triggered_run, poll_run, list_artifacts, download_artifact,
                                get_failed_job_logs, get_authenticated_login, get_repo_permissions)
        # Surface each transient-error retry (see github_api._RETRYABLE_STATUSES)
        # in this run's own log/GUI instead of it happening invisibly.
        github_api.set_log_hook(lambda msg: self.log(msg))

        self.status("Checking token and repository...")
        try:
            who = get_authenticated_login(self.token)
            self.log(f"Authenticated as: {who}")
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(
                f"Could not authenticate with this token at all (GitHub said: {e}). It may be expired, "
                "revoked, or mistyped. Use 'Forget saved login' and enter a fresh one.") from None

        if not repo_exists(self.owner, self.repo, self.token):
            self.log(f"{self.owner}/{self.repo} not found -- creating it as PRIVATE.")
            create_repo(self.repo, self.token, private=True)
        else:
            # Pre-flight permission check -- asks GitHub directly instead of
            # guessing from a git-level error after the fact. This is what a
            # real run needed last time: two different tokens both failed
            # with an identical "Permission ... denied" 403 from git itself,
            # which doesn't say WHY. This does.
            perms = get_repo_permissions(self.owner, self.repo, self.token)
            if perms is not None and not perms.get("push", False):
                raise RuntimeError(
                    f"Your token authenticates fine (as {who}), but GitHub reports it does NOT have push "
                    f"access to {self.owner}/{self.repo} (permissions: {perms}). Likely causes: "
                    "(1) a fine-grained token that doesn't have this exact repo selected, or has "
                    "Contents set to Read-only instead of Read and write; "
                    "(2) a classic token missing the 'repo' scope (public_repo alone isn't enough for a "
                    "private repo); "
                    "(3) if this account is in an organization with SAML SSO enforced, the token may need "
                    "a one-time 'Authorize' click next to it in GitHub Settings -> Developer settings -> "
                    "Personal access tokens. Use 'Forget saved login' to enter a different token.")
            self.log(f"Confirmed push access to {self.owner}/{self.repo}.")
            self.log(f"Using existing repository {self.owner}/{self.repo}.")

        self.status("Pushing project files...")
        self.git_push()

        self.status("Triggering the build workflow...")
        dispatch_time = trigger_workflow(self.owner, self.repo, WORKFLOW_FILE, BRANCH, self.token)
        self.log("Dispatched. Waiting for the run to register...")
        run = find_triggered_run(self.owner, self.repo, WORKFLOW_FILE, dispatch_time, self.token)
        self.log(f"Run #{run['run_number']} started: {run['html_url']}")

        self.status("Building on a Windows runner (usually a few minutes)...")
        final = poll_run(self.owner, self.repo, run["id"], self.token,
                         on_update=lambda s: self.status(f"Status: {s}"))

        if final.get("conclusion") == "success":
            self.log("Build succeeded. Downloading and extracting over this project folder...")
            artifacts = list_artifacts(self.owner, self.repo, run["id"], self.token)
            if not artifacts:
                self.log("No artifact was published -- check the workflow's upload-artifact step.")
            else:
                zip_path = os.path.join(PROJECT_ROOT, ".log", artifacts[0]["name"] + ".zip")
                download_artifact(artifacts[0]["archive_download_url"], self.token, zip_path)
                # Extract directly over PROJECT_ROOT -- the artifact's own tree is
                # bin/, Launch.vbs, VERSION.txt, etc., matching this layout exactly,
                # so this is the one step that turns source into something Launch.vbs
                # (already sitting right here) can actually run. No subfolder, no
                # second Launch.vbs to get confused about.
                with zipfile.ZipFile(zip_path) as z:
                    z.extractall(PROJECT_ROOT)
                exe_path = os.path.join(PROJECT_ROOT, "bin", "DOOM_IDLE.exe")
                if os.path.exists(exe_path):
                    self.log(f"bin/DOOM_IDLE.exe is in place ({os.path.getsize(exe_path)} bytes).")
                else:
                    self.log("WARNING: extraction finished but bin/DOOM_IDLE.exe still isn't there -- "
                             "check the artifact's internal structure.")
            self.status("Done -- ready. Double-click Launch.vbs.")
            self._call_on_main_thread(
                lambda: messagebox.showinfo("DOOM IDLE Setup", "Build succeeded. You can now double-click Launch.vbs."))
        else:
            self.log(f"Build finished with conclusion: {final.get('conclusion')}")
            self.log("Fetching the failed job's log...")
            log_text = get_failed_job_logs(self.owner, self.repo, run["id"], self.token)
            gh_log_path = os.path.join(LOG_DIR, "github_build.log")
            os.makedirs(LOG_DIR, exist_ok=True)
            with open(gh_log_path, "w", encoding="utf-8", errors="replace") as f:
                f.write(log_text)
            self.log(f"Full log saved to {gh_log_path}")
            for line in log_text.splitlines()[-30:]:
                self.log(line)
            self.status("Done -- build failed, see log.")
            self._call_on_main_thread(lambda: messagebox.showerror(
                "DOOM IDLE Setup", f"Build failed.\nLog: {gh_log_path}\nRun: {run.get('html_url')}"))


def _native_messagebox(title, text):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text, title, 0x10)
    except Exception:
        print(f"{title}: {text}")


def main():
    if sys.version_info < (3, 10):
        file_log("FATAL", "build_launcher", f"Python {sys.version} is too old (need 3.10+).")
        _native_messagebox("DOOM IDLE Setup", f"Python 3.10+ required; found {sys.version.split()[0]}.")
        return
    if not TK_OK:
        _native_messagebox("DOOM IDLE Setup",
                           "tkinter not installed. On Windows, reinstall Python from python.org with the "
                           "tcl/tk option checked. See .log/build_launcher.log for details.")
        return
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        file_log("FATAL", "build_launcher", "Unhandled exception before/during GUI:\n" + traceback.format_exc())
        raise
