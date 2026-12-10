"""QELHORA-Updater — Standalone Self-Update Helper Process (Python 3.10, zero GUI bloat).

Runs from a temporary copy inside %LOCALAPPDATA%\\QELHORA\\Updates\\run\\ so the installed
QELHORA directory is never locked during Inno Setup 6 file replacement.

Flow:
1. Wait cleanly for parent QELHORA.exe PID to exit using Windows WaitForSingleObject (no taskkill /F).
2. Re-verify installer SHA-256 before execution.
3. Launch verified Inno Setup 6 installer (interactive progress UI, UAC-compatible via ShellExecuteExW).
4. Wait for installer completion and inspect exit code.
5. Persist structured update_result.json in %LOCALAPPDATA%\\QELHORA\\update_result.json.
6. If succeeded and --restart is enabled, relaunch the updated QELHORA.exe.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import logging
import os
import subprocess
import sys
import time
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

SYNCHRONIZE = 0x00100000
WAIT_OBJECT_0 = 0x00000000
WAIT_TIMEOUT = 0x00000102
SEE_MASK_NOCLOSEPROCESS = 0x00000040
SW_SHOWNORMAL = 1


class SHELLEXECUTEINFOW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("fMask", wintypes.ULONG),
        ("hwnd", wintypes.HWND),
        ("lpVerb", wintypes.LPCWSTR),
        ("lpFile", wintypes.LPCWSTR),
        ("lpParameters", wintypes.LPCWSTR),
        ("lpDirectory", wintypes.LPCWSTR),
        ("nShow", ctypes.c_int),
        ("hInstApp", wintypes.HINSTANCE),
        ("lpIDList", ctypes.c_void_p),
        ("lpClass", wintypes.LPCWSTR),
        ("hkeyClass", wintypes.HKEY),
        ("dwHotKey", wintypes.DWORD),
        ("hIconOrMonitor", wintypes.HANDLE),
        ("hProcess", wintypes.HANDLE),
    ]


def _setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger("qelhora.updater_helper")
    log.setLevel(logging.INFO)
    if not log.handlers:
        fh = logging.FileHandler(str(log_path), encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        log.addHandler(fh)
    return log


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        while True:
            chunk = fp.read(256 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def wait_for_pid_exit(pid: int, timeout_sec: float = 45.0, log: Optional[logging.Logger] = None) -> bool:
    """Wait gracefully for QELHORA main process exit via Windows kernel32 handle."""
    if pid <= 0:
        return True
    if os.name != "nt":
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except OSError:
                return True
            time.sleep(0.2)
        return False

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, int(pid))
    if not handle:
        # Process already exited
        return True
    try:
        res = kernel32.WaitForSingleObject(handle, int(timeout_sec * 1000))
        if log:
            log.info("WaitForSingleObject(pid=%d) returned 0x%x", pid, res)
        return res == WAIT_OBJECT_0
    finally:
        kernel32.CloseHandle(handle)


def launch_installer_and_wait(installer_path: Path, extra_args: str, log: logging.Logger) -> int:
    """Launch Inno Setup installer with UAC compatibility and wait for exit code."""
    if os.name != "nt":
        proc = subprocess.run([str(installer_path)] + extra_args.split(), check=False)
        return int(proc.returncode)

    sei = SHELLEXECUTEINFOW()
    sei.cbSize = ctypes.sizeof(SHELLEXECUTEINFOW)
    sei.fMask = SEE_MASK_NOCLOSEPROCESS
    sei.hwnd = None
    sei.lpVerb = "open"
    sei.lpFile = str(installer_path)
    sei.lpParameters = extra_args
    sei.lpDirectory = str(installer_path.parent)
    sei.nShow = SW_SHOWNORMAL

    shell32 = ctypes.windll.shell32
    kernel32 = ctypes.windll.kernel32
    ok = shell32.ShellExecuteExW(ctypes.byref(sei))
    if not ok:
        err = ctypes.GetLastError()
        log.error("ShellExecuteExW failed with Win32 error %d", err)
        # 1223 = ERROR_CANCELLED (user declined UAC prompt)
        return 1223 if err == 1223 else -int(err or 1)

    if not sei.hProcess:
        log.warning("Installer launched without waitable handle; assuming success.")
        return 0

    try:
        kernel32.WaitForSingleObject(sei.hProcess, 0xFFFFFFFF)  # INFINITE
        code = wintypes.DWORD(0)
        kernel32.GetExitCodeProcess(sei.hProcess, ctypes.byref(code))
        return int(code.value)
    finally:
        kernel32.CloseHandle(sei.hProcess)


def write_result(result_path: Path, payload: dict) -> None:
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="QELHORA Self-Update Helper")
    parser.add_argument("--pid", type=int, default=0, help="Main QELHORA.exe PID to wait for")
    parser.add_argument("--installer", required=True, help="Path to verified Inno Setup installer")
    parser.add_argument("--sha256", required=True, help="Expected SHA-256 hex digest")
    parser.add_argument("--prev-version", required=True)
    parser.add_argument("--new-version", required=True)
    parser.add_argument("--target-exe", required=True, help="Path to QELHORA.exe to relaunch")
    parser.add_argument("--result-file", required=True)
    parser.add_argument("--log-file", required=True)
    parser.add_argument("--notes-file", default="")
    parser.add_argument("--restart", action="store_true")
    parser.add_argument("--installer-args", default="/CLOSEAPPLICATIONS /NORESTART")
    args = parser.parse_args(argv)

    log = _setup_logger(Path(args.log_file))
    installer_path = Path(args.installer)
    result_path = Path(args.result_file)
    release_notes = ""
    if args.notes_file and Path(args.notes_file).exists():
        try:
            release_notes = Path(args.notes_file).read_text(encoding="utf-8")
        except Exception:
            pass

    log.info(
        "QELHORA-Updater started: %s -> %s (pid=%d, installer=%s)",
        args.prev_version,
        args.new_version,
        args.pid,
        installer_path,
    )

    # 1. Wait cleanly for main app exit
    exited = wait_for_pid_exit(args.pid, timeout_sec=45.0, log=log)
    if not exited:
        msg = "QELHORA tidak menutup dalam batas waktu 45 detik; instalasi dibatalkan agar file tidak korup."
        log.error(msg)
        write_result(
            result_path,
            {
                "status": "failed",
                "exit_code": -2,
                "message": msg,
                "previous_version": args.prev_version,
                "new_version": args.new_version,
                "installer_path": str(installer_path),
                "release_notes": release_notes,
                "log_path": str(args.log_file),
                "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        )
        return 2

    # Brief grace pause for Windows file handle release
    time.sleep(0.5)

    # 2. Re-verify installer existence & SHA-256
    if not installer_path.exists():
        msg = f"Berkas installer tidak ditemukan: {installer_path}"
        log.error(msg)
        write_result(
            result_path,
            {
                "status": "failed",
                "exit_code": -3,
                "message": msg,
                "previous_version": args.prev_version,
                "new_version": args.new_version,
                "installer_path": str(installer_path),
                "release_notes": release_notes,
                "log_path": str(args.log_file),
                "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        )
        return 3

    actual_sha = compute_sha256(installer_path)
    if actual_sha != args.sha256.strip().lower():
        msg = "Verifikasi ulang SHA-256 installer gagal sebelum eksekusi. Instalasi dibatalkan demi keamanan."
        log.error("%s (expected=%s actual=%s)", msg, args.sha256, actual_sha)
        write_result(
            result_path,
            {
                "status": "failed",
                "exit_code": -4,
                "message": msg,
                "previous_version": args.prev_version,
                "new_version": args.new_version,
                "installer_path": str(installer_path),
                "release_notes": release_notes,
                "log_path": str(args.log_file),
                "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        )
        return 4

    # 3. Launch verified Inno Setup installer and wait
    log.info("Launching verified installer: %s %s", installer_path, args.installer_args)
    exit_code = launch_installer_and_wait(installer_path, args.installer_args, log)
    log.info("Installer finished with exit code: %d", exit_code)

    if exit_code == 0:
        status = "success"
        msg = f"QELHORA berhasil diperbarui dari {args.prev_version} ke {args.new_version}."
    elif exit_code in (2, 5, 1223):
        # Inno Setup exit code 2/5 = user cancelled; Win32 1223 = UAC cancelled
        status = "cancelled"
        msg = "Instalasi pembaruan dibatalkan oleh pengguna. Data pengguna tetap aman."
    else:
        status = "failed"
        msg = f"Installer selesai dengan kode galat {exit_code}. Data pengguna tetap aman."

    write_result(
        result_path,
        {
            "status": status,
            "exit_code": exit_code,
            "message": msg,
            "previous_version": args.prev_version,
            "new_version": args.new_version,
            "installer_path": str(installer_path),
            "release_notes": release_notes,
            "log_path": str(args.log_file),
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )

    # 4. Relaunch QELHORA if requested (or after failure so user sees recovery dialog)
    target_exe = Path(args.target_exe)
    if target_exe.exists() and (args.restart or status == "failed"):
        log.info("Relaunching QELHORA: %s", target_exe)
        try:
            creationflags = 0x00000008 | 0x00000200 if os.name == "nt" else 0
            subprocess.Popen([str(target_exe)], cwd=str(target_exe.parent), creationflags=creationflags)
        except Exception as exc:
            log.error("Failed to relaunch %s: %s", target_exe, exc)

    return 0 if status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
