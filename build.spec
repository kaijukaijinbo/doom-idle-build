# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for the chunk-1 stub app.
#
# ONE-FILE mode, deliberately: the previous version of this spec used
# exclude_binaries=True + COLLECT(), which is *one-folder* mode -- its real
# output is a dist/DOOM_IDLE/ directory containing DOOM_IDLE.exe plus a
# sibling _internal/ folder (the Python runtime DLL, Tcl/Tk DLLs, etc.) that
# the exe cannot run without. The release-assembly workflow step only ever
# copied the bare .exe out of that folder and left _internal/ behind, which
# would have produced a bin/DOOM_IDLE.exe that fails to launch with a
# missing-DLL error on the very first real end-user machine -- Launch.vbs
# only checks that bin/DOOM_IDLE.exe *exists* (item #29/#36 in
# BUNDLE_REDTEAM.md), so this would NOT have been caught by any check already
# in place; it would only have surfaced as a confusing runtime failure after
# a build that reported success. One-file mode below produces a single,
# truly standalone dist/DOOM_IDLE.exe (slower to start -- it self-extracts
# to a temp dir each run -- but nothing else to go missing), matching what
# the README/Launch.vbs already assume: one .exe, nothing alongside it.
a = Analysis(
    ["doom_idle/__main__.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=["tkinter", "tkinter.ttk"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="DOOM_IDLE",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    windowed=True,
)
