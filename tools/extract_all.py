#!/usr/bin/env python3
"""
extract_all.py — ships ALONGSIDE the distributed zip, not inside it (a
script inside the zip can't run until something has already extracted the
zip). Run this first:

    python extract_all.py DOOM_IDLE_Windows_v1.0.0.zip [dest_dir]

Logs every file written or skipped to .log/extract.log (created under
dest_dir), checks for MAX_PATH overruns (BUNDLE_REDTEAM.md item 13) and for
OneDrive placeholder corruption via a post-write size check (item 14).
"""
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from doomidle_log import append_log  # noqa: E402

MAX_PATH_WARN = 255


def extract(zip_path, dest_dir):
    log_path = os.path.join(dest_dir, ".log", "extract.log")
    written, skipped, errors = 0, 0, 0
    total_bytes = 0

    if not os.path.exists(zip_path):
        append_log(log_path, "FATAL", "extract", f"zip not found: {zip_path}")
        print(f"ERROR: {zip_path} not found")
        return 1

    os.makedirs(dest_dir, exist_ok=True)
    append_log(log_path, "INFO", "extract", f"starting extraction of {zip_path} -> {dest_dir}")

    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            dest_path = os.path.join(dest_dir, info.filename)
            if len(os.path.abspath(dest_path)) > MAX_PATH_WARN:
                append_log(log_path, "WARN", "extract",
                          f"path exceeds {MAX_PATH_WARN} chars, may hit Windows MAX_PATH: {dest_path}")
            try:
                z.extract(info, dest_dir)
                if not info.is_dir():
                    actual_size = os.path.getsize(dest_path)
                    if actual_size != info.file_size:
                        append_log(log_path, "ERROR", "extract",
                                  f"size mismatch after write (possible OneDrive placeholder): "
                                  f"{dest_path} expected {info.file_size} got {actual_size}")
                        errors += 1
                    else:
                        append_log(log_path, "INFO", "extract", f"wrote {info.filename} ({actual_size} bytes)")
                        written += 1
                        total_bytes += actual_size
            except Exception as e:  # noqa: BLE001 — we want every failure logged, not just some
                append_log(log_path, "ERROR", "extract", f"failed to write {info.filename}: {e!r}")
                skipped += 1
                errors += 1

    summary = f"Extracted {written} files, {total_bytes} bytes total, {errors} errors ({skipped} skipped)."
    append_log(log_path, "INFO", "extract", summary)
    print(summary)
    print(f"Log: {log_path}")
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_all.py <zip_path> [dest_dir]")
        sys.exit(1)
    zip_path = sys.argv[1]
    dest_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(os.path.basename(zip_path))[0]
    sys.exit(extract(zip_path, dest_dir))
