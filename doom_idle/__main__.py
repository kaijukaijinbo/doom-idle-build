#!/usr/bin/env python3
"""
doom_idle/__main__.py -- CHUNK 1 STUB. Opens a window confirming the build
pipeline works, then exits. The real engine arrives in chunk 3.
"""
import os
import sys
import argparse
import datetime
import traceback


def get_log_dir():
    if getattr(sys, "frozen", False):
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(sys.executable)))  # bin/ -> release root
    else:
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # doom_idle/ -> project root
    return os.path.join(app_dir, ".log")


LOG_PATH = os.path.join(get_log_dir(), "runtime.log")


def log(level, message):
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] [{level}] [runtime] {message}\n")
    except OSError:
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--art", choices=["final", "temp"], default="final")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    log("INFO", f"starting -- art={args.art} seed={args.seed} exe={sys.executable} frozen={getattr(sys,'frozen',False)}")

    try:
        import tkinter as tk
    except ImportError as e:
        log("FATAL", f"tkinter import failed: {e!r}")
        sys.exit(1)

    try:
        root = tk.Tk()
        root.title("DOOM IDLE")
        root.geometry("320x200")
        root.configure(bg="black")
        font = ("Courier", 10, "bold")
        tk.Label(root, text="DOOM IDLE", fg="white", bg="black", font=font).pack(pady=(40, 4))
        tk.Label(root, text="BUILD VERIFIED", fg="white", bg="black", font=font).pack(pady=4)
        tk.Label(root, text=f"art={args.art}  seed={args.seed}", fg="white", bg="black", font=font).pack(pady=4)
        root.after(5000, root.destroy)
        root.mainloop()
        log("INFO", "clean exit after 5000ms display")
    except Exception:
        log("FATAL", "unhandled exception:\n" + traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
