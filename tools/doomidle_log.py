#!/usr/bin/env python3
"""
doomidle_log.py — the one place that formats a log line, per docs/LOG_SCHEMA.md.
Every new entry point in this addition (extract_all.py, install_and_log.py,
verify_bundle.py, build_launcher.pyw) imports this instead of rolling its
own timestamp formatting.
"""
import os
import datetime


def log_line(level, component, message):
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"[{ts}] [{level}] [{component}] {message}"


def append_log(path, level, component, message):
    """Appends one line, creating the file/dir if needed. Never raises —
    logging failing should never be the reason the calling tool crashes
    (see BUNDLE_REDTEAM.md item 40); callers that need to know a write
    failed should check the return value."""
    line = log_line(level, component, message)
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        return True
    except OSError:
        return False
