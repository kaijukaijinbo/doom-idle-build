#!/usr/bin/env python3
"""
install_and_log.py — wraps `pip install -r requirements.txt` so the full
output (including which exact wheel failed, if one does) lands in
.log/install.log, not just the console. Use this instead of raw pip.

    python install_and_log.py
"""
import os
import sys
import subprocess

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from doomidle_log import append_log  # noqa: E402

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".log", "install.log")
REQS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")


def run_logged(cmd, label):
    append_log(LOG_PATH, "INFO", "install", f"running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    for line in (result.stdout + result.stderr).splitlines():
        append_log(LOG_PATH, "INFO" if result.returncode == 0 else "ERROR", "install", line)
    append_log(LOG_PATH, "INFO", "install", f"{label} exit code: {result.returncode}")
    return result.returncode == 0


def main():
    append_log(LOG_PATH, "INFO", "install", f"python: {sys.version}")

    ok = run_logged([sys.executable, "-m", "ensurepip", "--upgrade"], "ensurepip")
    if not ok:
        append_log(LOG_PATH, "WARN", "install", "ensurepip failed or pip already present — continuing")

    if not os.path.exists(REQS):
        append_log(LOG_PATH, "ERROR", "install", f"requirements.txt not found at {REQS}")
        print(f"ERROR: {REQS} not found. See {LOG_PATH}")
        return 1

    try:
        ok = run_logged([sys.executable, "-m", "pip", "install", "--timeout", "15", "-r", REQS], "pip install")
    except subprocess.TimeoutExpired:
        append_log(LOG_PATH, "ERROR", "install", "pip install timed out after 120s — likely no network/proxy block")
        print(f"ERROR: install timed out (no internet or a proxy is blocking pypi.org). See {LOG_PATH}")
        return 1

    if ok:
        print(f"Install succeeded. Log: {LOG_PATH}")
        return 0
    else:
        print(f"Install FAILED — see {LOG_PATH} for the exact package/error.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
