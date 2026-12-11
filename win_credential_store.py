#!/usr/bin/env python3
"""
win_credential_store.py -- saves/loads a secret via Windows Credential
Manager (the same encrypted-at-rest store Windows uses for saved Wi-Fi and
RDP passwords), using ctypes calls to advapi32.dll directly. No new pip
dependency (no pywin32/keyring) -- consistent with how this project already
uses ctypes.windll for the native message-box fallback.

Deliberately NOT a file in the project folder: this is why a credential
saved here can't end up in a git commit or a zipped bundle by accident, the
way a plaintext token file could.

On any non-Windows platform, every function here is a no-op that returns
None/False rather than raising -- so this module is safe to import and
call during this sandbox's own verification, which has no Windows to
actually exercise the Credential Manager API against (see
verify_bundle.py's NOT TESTED entry for this).
"""
import sys

_IS_WINDOWS = sys.platform == "win32"

CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2


def _advapi32():
    import ctypes
    return ctypes.windll.advapi32


def save_secret(target_name, secret_text):
    """Stores secret_text under target_name. Returns True on success."""
    if not _IS_WINDOWS:
        return False
    import ctypes
    from ctypes import wintypes

    class CREDENTIAL(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    blob = secret_text.encode("utf-16-le")
    blob_buf = ctypes.create_string_buffer(blob, len(blob))
    cred = CREDENTIAL()
    cred.Flags = 0
    cred.Type = CRED_TYPE_GENERIC
    cred.TargetName = target_name
    cred.Comment = None
    cred.CredentialBlobSize = len(blob)
    cred.CredentialBlob = ctypes.cast(blob_buf, ctypes.POINTER(ctypes.c_byte))
    cred.Persist = CRED_PERSIST_LOCAL_MACHINE
    cred.AttributeCount = 0
    cred.Attributes = None
    cred.TargetAlias = None
    cred.UserName = "doom_idle_setup"
    try:
        return bool(_advapi32().CredWriteW(ctypes.byref(cred), 0))
    except OSError:
        return False


def load_secret(target_name):
    """Returns the stored string for target_name, or None if not found/
    not on Windows/any API error -- never raises, so a missing credential
    is indistinguishable from "first run" to the caller."""
    if not _IS_WINDOWS:
        return None
    import ctypes
    from ctypes import wintypes

    class CREDENTIAL(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    try:
        advapi32 = _advapi32()
        cred_ptr = ctypes.c_void_p()
        ok = advapi32.CredReadW(target_name, CRED_TYPE_GENERIC, 0, ctypes.byref(cred_ptr))
        if not ok:
            return None
        cred = ctypes.cast(cred_ptr, ctypes.POINTER(CREDENTIAL)).contents
        raw = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
        advapi32.CredFree(cred_ptr)
        return raw.decode("utf-16-le")
    except OSError:
        return None


def delete_secret(target_name):
    if not _IS_WINDOWS:
        return False
    import ctypes
    try:
        return bool(_advapi32().CredDeleteW(target_name, CRED_TYPE_GENERIC, 0))
    except OSError:
        return False
