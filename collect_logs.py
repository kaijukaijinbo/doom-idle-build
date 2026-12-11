#!/usr/bin/env python3
"""
collect_logs.py — bundles .log/, VERSION.txt, manifest.json, and basic
system info into DOOM_IDLE_debug_bundle.zip: the one file to attach to a
bug report. See README.md's troubleshooting section.

    python collect_logs.py
"""
import os
import sys
import json
import platform
import zipfile
import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_ZIP = os.path.join(ROOT, "DOOM_IDLE_debug_bundle.zip")


def gather_system_info():
    info = {
        "collected_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "python_version": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "install_path": ROOT,
    }
    return info


def main():
    with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        log_dir = os.path.join(ROOT, ".log")
        n_logs = 0
        if os.path.isdir(log_dir):
            for fname in os.listdir(log_dir):
                fpath = os.path.join(log_dir, fname)
                if os.path.isfile(fpath):
                    z.write(fpath, arcname=os.path.join(".log", fname))
                    n_logs += 1
        else:
            print("WARNING: no .log/ folder found — nothing has run yet, or it was deleted.")

        for extra in ("VERSION.txt", "manifest.json"):
            p = os.path.join(ROOT, extra)
            if os.path.exists(p):
                z.write(p, arcname=extra)

        info = gather_system_info()
        z.writestr("system_info.json", json.dumps(info, indent=2))

    print(f"Collected {n_logs} log file(s) + system info into: {OUT_ZIP}")
    print("Attach this single file to your bug report.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
