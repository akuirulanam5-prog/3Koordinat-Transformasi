"""GitHub Releases Update Management Service for QELHORA.

Features:
- Semantic Version comparison (`packaging.version.Version`)
- Stable & Beta release channels (filters draft/prerelease accurately)
- 24-hour check throttling & background QRunnable workers (never blocks GUI)
- Trusted HTTPS host validation (github.com / *.githubusercontent.com)
- Mandatory SHA-256 verification (GitHub asset `digest` or accompanying `.sha256` / `SHA256SUMS.txt`)
- Refuses automatic execution when checksum is absent or mismatched
- Clean error handling for offline, 404, 403 rate-limit, timeout, invalid JSON, cancellation.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional

from packaging.version import InvalidVersion, Version
from PySide6.QtCore import QObject, QRunnable, Signal

from kbs.app_meta import (
    ALLOWED_DOWNLOAD_HOSTS,
    EXECUTABLE_NAME,
    GITHUB_API_ALL_RELEASES,
    GITHUB_API_LATEST_RELEASE,
    GITHUB_RELEASES_URL,
    INSTALLER_PREFIX,
    PRODUCT_NAME,
    UPDATER_EXECUTABLE_NAME,
    VERSION,
    get_update_log_path,
    get_update_result_path,
    get_updates_dir,
)

logger = logging.getLogger("qelhora.updater")

UpdateStatus = Literal[
    "up_to_date",
    "update_available",
    "no_release",
    "no_internet",
    "rate_limited",
    "check_failed",
]


@dataclass(frozen=True)
class UpdateReleaseInfo:
    version: str
    tag_name: str
    name: str
    published_at: str
    release_notes: str
    html_url: str
    prerelease: bool
    installer_name: str
    installer_url: str
    installer_size_bytes: int
    expected_sha256: str  # hex lowercase, empty if unavailable
    checksum_url: str  # optional .sha256 or SHA256SUMS.txt URL


@dataclass(frozen=True)
class UpdateCheckResult:
    status: UpdateStatus
    current_version: str
    message: str
    release: Optional[UpdateReleaseInfo] = None


def parse_semver(raw: str) -> Optional[Version]:
    """Parse version tags like 'v2.2.0', '2.2.0-beta.1' into packaging.version.Version."""
    if not raw or not isinstance(raw, str):
        return None
    cleaned = raw.strip()
    if cleaned.lower().startswith("v"):
        cleaned = cleaned[1:]
    try:
        return Version(cleaned)
    except InvalidVersion:
        return None


def is_trusted_https_url(url: str) -> bool:
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme.lower() != "https":
            return False
        host = (p.hostname or "").lower()
        return any(host == h or host.endswith("." + h) for h in ALLOWED_DOWNLOAD_HOSTS)
    except Exception:
        return False


def should_auto_check(frequency: str, last_check_iso: str) -> bool:
    """Return True when automatic update checking should run on this startup."""
    freq = (frequency or "startup").strip().lower()
    if freq in ("manual", "disabled"):
        return False
    if freq == "startup":
        return True
    # Optional 24h throttle if user explicitly selects '24h'
    if not last_check_iso:
        return True
    try:
        last = datetime.fromisoformat(last_check_iso.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - last) >= timedelta(hours=24)
    except Exception:
        return True


def _extract_sha256_from_digest(digest_field: Any) -> str:
    if not isinstance(digest_field, str):
        return ""
    s = digest_field.strip().lower()
    if s.startswith("sha256:"):
        s = s[7:].strip()
    if len(s) == 64 and all(c in "0123456789abcdef" for c in s):
        return s
    return ""


def _parse_checksum_text(text: str, target_filename: str) -> str:
    """Extract 64-hex SHA-256 for `target_filename` from `.sha256` or `SHA256SUMS.txt`."""
    tgt = target_filename.lower()
    for line in text.splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        cand = parts[0].lower()
        if len(cand) == 64 and all(c in "0123456789abcdef" for c in cand):
            if len(parts) == 1 or tgt in line.lower():
                return cand
    return ""


def evaluate_release_payload(
    payload: Any,
    current_version: str = VERSION,
    channel: str = "Stable",
) -> UpdateCheckResult:
    """Pure, deterministic evaluator for GitHub Release JSON (single release dict or list)."""
    cur_v = parse_semver(current_version)
    if cur_v is None:
        return UpdateCheckResult("check_failed", current_version, f"Invalid local version: {current_version}")

    # Normalize to list of candidate releases
    releases: List[Dict[str, Any]]
    if isinstance(payload, dict):
        releases = [payload]
    elif isinstance(payload, list):
        releases = [r for r in payload if isinstance(r, dict)]
    else:
        return UpdateCheckResult("check_failed", current_version, "Invalid GitHub release JSON format.")

    # Filter drafts & prereleases according to channel
    candidates: List[tuple[Version, Dict[str, Any]]] = []
    for rel in releases:
        if rel.get("draft", False):
            continue
        is_pre = bool(rel.get("prerelease", False))
        if channel.lower() == "stable" and is_pre:
            continue
        ver = parse_semver(str(rel.get("tag_name", "")))
        if ver is not None:
            candidates.append((ver, rel))

    if not candidates:
        return UpdateCheckResult(
            "no_release",
            current_version,
            f"Belum ada GitHub Release {channel} yang dipublikasikan untuk {PRODUCT_NAME}.",
        )

    candidates.sort(key=lambda pair: pair[0], reverse=True)
    latest_v, rel = candidates[0]

    # Locate QELHORA Windows installer asset (.exe) & optional checksum file
    installer_name = ""
    installer_url = ""
    installer_size = 0
    expected_sha256 = ""
    checksum_url = ""

    for asset in rel.get("assets", []) or []:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name", ""))
        dl = str(asset.get("browser_download_url", ""))
        low = name.lower()
        if low.endswith(".exe") and (
            low.startswith(INSTALLER_PREFIX.lower()) or "setup" in low or "qelhora" in low
        ):
            installer_name = name
            installer_url = dl
            installer_size = int(asset.get("size", 0) or 0)
            expected_sha256 = _extract_sha256_from_digest(asset.get("digest"))
        elif low.endswith(".sha256") or low == "sha256sums.txt":
            checksum_url = dl

    info = UpdateReleaseInfo(
        version=str(latest_v),
        tag_name=str(rel.get("tag_name", f"v{latest_v}")),
        name=str(rel.get("name") or f"{PRODUCT_NAME} {latest_v}"),
        published_at=str(rel.get("published_at", ""))[:10],
        release_notes=str(rel.get("body") or "Tidak ada catatan rilis."),
        html_url=str(rel.get("html_url") or GITHUB_RELEASES_URL),
        prerelease=bool(rel.get("prerelease", False)),
        installer_name=installer_name,
        installer_url=installer_url,
        installer_size_bytes=installer_size,
        expected_sha256=expected_sha256,
        checksum_url=checksum_url,
    )

    if latest_v > cur_v:
        return UpdateCheckResult(
            "update_available",
            current_version,
            f"A new version of {PRODUCT_NAME} is available ({latest_v}).",
            release=info,
        )

    return UpdateCheckResult(
        "up_to_date",
        current_version,
        f"{PRODUCT_NAME} is up to date.",
        release=info,
    )


def fetch_github_releases(
    channel: str = "Stable",
    timeout_sec: float = 10.0,
    fetcher: Optional[Callable[[str, float], bytes]] = None,
) -> UpdateCheckResult:
    """Query GitHub Releases API safely with strict TLS verification and clear error states."""
    url = GITHUB_API_LATEST_RELEASE if channel.lower() == "stable" else GITHUB_API_ALL_RELEASES
    try:
        if fetcher is not None:
            raw_bytes = fetcher(url, timeout_sec)
        else:
            req = urllib.request.Request(
                url,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"{PRODUCT_NAME}/{VERSION}",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                raw_bytes = resp.read()
        payload = json.loads(raw_bytes.decode("utf-8"))
        res = evaluate_release_payload(payload, VERSION, channel)
        logger.info("Update check [%s]: %s (%s)", channel, res.status, res.message)
        return res
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return UpdateCheckResult(
                "no_release",
                VERSION,
                f"Belum ada GitHub Release {channel} yang dipublikasikan di repository resmi.",
            )
        if exc.code in (403, 429):
            return UpdateCheckResult(
                "rate_limited",
                VERSION,
                "Batas permintaan GitHub API tercapai sementara (Rate Limit). Coba lagi beberapa saat lagi.",
            )
        return UpdateCheckResult("check_failed", VERSION, f"Pemeriksaan gagal (HTTP {exc.code}).")
    except (urllib.error.URLError, TimeoutError, OSError):
        return UpdateCheckResult(
            "no_internet",
            VERSION,
            "Unable to check for updates. Please check your internet connection.",
        )
    except (ValueError, json.JSONDecodeError):
        return UpdateCheckResult("check_failed", VERSION, "Respons metadata GitHub Release tidak valid.")


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        while True:
            chunk = fp.read(256 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def verify_file_sha256(path: Path, expected_hex: str) -> bool:
    exp = expected_hex.strip().lower()
    if len(exp) != 64:
        return False
    return compute_file_sha256(path) == exp


def check_authenticode_signature(path: Path) -> Dict[str, Any]:
    """Optional Windows Authenticode inspection (informational extra layer alongside SHA-256)."""
    if os.name != "nt" or not path.exists():
        return {"checked": False, "status": "NotApplicable", "signer": ""}
    try:
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            f"$s = Get-AuthenticodeSignature -FilePath '{str(path)}'; "
            "Write-Output ($s.Status.ToString() + '|' + ($s.SignerCertificate.Subject))",
        ]
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=6, creationflags=0x08000000)
        parts = (cp.stdout or "").strip().split("|", 1)
        return {
            "checked": True,
            "status": parts[0] if parts else "Unknown",
            "signer": parts[1] if len(parts) > 1 else "",
        }
    except Exception:
        return {"checked": False, "status": "Unavailable", "signer": ""}


def download_and_verify_installer(
    release: UpdateReleaseInfo,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    detailed_progress_cb: Optional[Callable[[int, int, float, float], None]] = None,
    cancel_flag: Optional[Callable[[], bool]] = None,
    dest_dir: Optional[Path] = None,
    timeout_sec: float = 60.0,
    max_retries: int = 5,
) -> Path:
    """Download installer over trusted HTTPS into %LOCALAPPDATA%\\QELHORA\\Updates with Range resume & SHA-256."""
    if not release.installer_url or not release.installer_name:
        raise RuntimeError("Asset installer Windows (.exe) tidak ditemukan pada rilis ini.")
    if not is_trusted_https_url(release.installer_url):
        raise RuntimeError("URL unduhan ditolak karena bukan berasal dari domain HTTPS GitHub resmi.")
    if not release.installer_name.lower().endswith(".exe"):
        raise RuntimeError("Asset unduhan bukan berkas installer Windows (.exe) yang valid.")

    # Resolve expected SHA-256 (either from release metadata digest or companion .sha256 / SHA256SUMS.txt)
    expected_hash = release.expected_sha256
    if not expected_hash and release.checksum_url:
        if not is_trusted_https_url(release.checksum_url):
            raise RuntimeError("URL checksum ditolak karena bukan domain HTTPS GitHub resmi.")
        req_c = urllib.request.Request(release.checksum_url, headers={"User-Agent": f"{PRODUCT_NAME}/{VERSION}"})
        with urllib.request.urlopen(req_c, timeout=timeout_sec) as rc:
            expected_hash = _parse_checksum_text(rc.read().decode("utf-8", errors="replace"), release.installer_name)

    if not expected_hash:
        raise RuntimeError(
            "Checksum SHA-256 tidak tersedia pada rilis ini. Demi keamanan, instalasi otomatis dibatalkan; "
            "silakan buka halaman GitHub Release untuk verifikasi manual."
        )

    target_dir = dest_dir or get_updates_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    # Check free disk space (require at least 2x installer size or 250 MB)
    need_bytes = max(release.installer_size_bytes * 2, 250 * 1024 * 1024)
    free_bytes = shutil.disk_usage(str(target_dir)).free
    if free_bytes < need_bytes:
        raise RuntimeError("Ruang penyimpanan disk sementara tidak mencukupi untuk mengunduh pembaruan.")

    dest_file = target_dir / release.installer_name
    part_file = target_dir / (release.installer_name + ".part")

    # Start fresh for new download attempt; resume across transient socket aborts (e.g. WinError 10053)
    part_file.unlink(missing_ok=True)
    downloaded = 0
    total = int(release.installer_size_bytes or 0)
    t_start = time.monotonic()
    last_err: Optional[Exception] = None

    for attempt in range(1, max(1, int(max_retries)) + 1):
        if cancel_flag and cancel_flag():
            part_file.unlink(missing_ok=True)
            raise RuntimeError("Unduhan dibatalkan oleh pengguna.")

        headers = {
            "User-Agent": f"{PRODUCT_NAME}/{VERSION}",
            "Connection": "close",
        }
        if downloaded > 0:
            headers["Range"] = f"bytes={downloaded}-"

        req = urllib.request.Request(release.installer_url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                status_code = int(getattr(resp, "status", 200) or 200)
                if status_code >= 400:
                    raise RuntimeError(f"Unduhan gagal dengan status HTTP {status_code}.")

                # If server ignored Range (200 instead of 206), restart file cleanly from byte 0
                if downloaded > 0 and status_code != 206:
                    downloaded = 0
                    mode = "wb"
                else:
                    mode = "ab" if downloaded > 0 else "wb"

                cl = int(resp.headers.get("Content-Length") or 0)
                if total <= 0 and cl > 0:
                    total = downloaded + cl

                with part_file.open(mode) as fp:
                    while True:
                        if cancel_flag and cancel_flag():
                            raise RuntimeError("Unduhan dibatalkan oleh pengguna.")
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        fp.write(chunk)
                        downloaded += len(chunk)
                        elapsed = max(0.05, time.monotonic() - t_start)
                        speed_bps = downloaded / elapsed
                        eta_sec = ((total - downloaded) / speed_bps) if (total > downloaded and speed_bps > 1.0) else 0.0
                        if progress_cb:
                            progress_cb(downloaded, total)
                        if detailed_progress_cb:
                            detailed_progress_cb(downloaded, total, speed_bps, eta_sec)
            last_err = None
            break
        except PermissionError:
            part_file.unlink(missing_ok=True)
            raise
        except RuntimeError:
            part_file.unlink(missing_ok=True)
            raise
        except (
            urllib.error.URLError,
            ConnectionError,
            TimeoutError,
            http.client.IncompleteRead,
            OSError,
        ) as exc:
            last_err = exc
            logger.warning(
                "Download attempt %d/%d interrupted at %d bytes (%s); retrying with Range resume...",
                attempt,
                max_retries,
                downloaded,
                exc,
            )
            if attempt < max_retries:
                time.sleep(min(2.0, 0.35 * attempt))

    if last_err is not None:
        part_file.unlink(missing_ok=True)
        raise last_err

    if release.installer_size_bytes > 0 and downloaded != release.installer_size_bytes:
        part_file.unlink(missing_ok=True)
        raise RuntimeError(
            f"Ukuran berkas unduhan tidak sesuai metadata ({downloaded} vs {release.installer_size_bytes} bytes). "
            "Berkas yang tidak lengkap telah dihapus."
        )

    if not verify_file_sha256(part_file, expected_hash):
        part_file.unlink(missing_ok=True)
        raise RuntimeError("Verifikasi SHA-256 GAGAL (checksum tidak cocok). Berkas dihapus demi keamanan.")

    if dest_file.exists():
        dest_file.unlink()
    part_file.rename(dest_file)
    sig_info = check_authenticode_signature(dest_file)
    logger.info("Verified installer SHA-256 OK: %s (Authenticode=%s)", dest_file, sig_info.get("status"))
    return dest_file


@dataclass(frozen=True)
class UpdateCompletionResult:
    status: Literal["success", "cancelled", "failed"]
    exit_code: int
    message: str
    previous_version: str
    new_version: str
    installer_path: str
    release_notes: str
    log_path: str
    timestamp_utc: str
    version_verified: bool


def locate_updater_helper_binary() -> Optional[Path]:
    """Find installed QELHORA-Updater.exe next to QELHORA.exe (or in dist/ for dev builds)."""
    if getattr(sys, "frozen", False):
        cand = Path(sys.executable).resolve().parent / UPDATER_EXECUTABLE_NAME
        if cand.exists():
            return cand
    dev_cand = Path(__file__).resolve().parents[2] / "dist" / "QELHORA" / UPDATER_EXECUTABLE_NAME
    if dev_cand.exists():
        return dev_cand
    return None


def prepare_and_launch_self_update(
    installer_path: Path,
    expected_sha256: str,
    new_version: str,
    release_notes: str = "",
    auto_restart: bool = True,
    installer_args: str = "/CLOSEAPPLICATIONS /NORESTART",
) -> Path:
    """Copy QELHORA-Updater.exe to temp run folder, verify installer SHA-256, and launch detached."""
    if not installer_path.exists():
        raise FileNotFoundError(f"Installer tidak ditemukan: {installer_path}")
    if not verify_file_sha256(installer_path, expected_sha256):
        raise RuntimeError("Verifikasi SHA-256 gagal sebelum menjalankan updater. Instalasi dibatalkan.")

    updates_dir = get_updates_dir()
    run_dir = updates_dir / "run"
    run_dir.mkdir(parents=True, exist_ok=True)

    # Save release notes for post-update popup
    notes_file = run_dir / "release_notes.md"
    notes_file.write_text(release_notes or "", encoding="utf-8")

    # Target executable to relaunch after installation
    if getattr(sys, "frozen", False):
        target_exe = Path(sys.executable).resolve()
    else:
        target_exe = Path(__file__).resolve().parents[2] / "dist" / "QELHORA" / EXECUTABLE_NAME

    result_file = get_update_result_path()
    log_file = get_update_log_path()

    helper_src = locate_updater_helper_binary()
    common_args = [
        "--pid",
        str(os.getpid()),
        "--installer",
        str(installer_path),
        "--sha256",
        expected_sha256.strip().lower(),
        "--prev-version",
        VERSION,
        "--new-version",
        new_version,
        "--target-exe",
        str(target_exe),
        "--result-file",
        str(result_file),
        "--log-file",
        str(log_file),
        "--notes-file",
        str(notes_file),
        "--installer-args",
        installer_args,
    ]
    if auto_restart:
        common_args.append("--restart")

    if helper_src is not None:
        helper_copy = run_dir / UPDATER_EXECUTABLE_NAME
        shutil.copy2(helper_src, helper_copy)
        cmd = [str(helper_copy)] + common_args
    else:
        # Dev mode fallback: copy updater_helper.py to run_dir and execute with Python 3.10
        py_src = Path(__file__).resolve().parents[1] / "updater_helper.py"
        py_copy = run_dir / "updater_helper.py"
        shutil.copy2(py_src, py_copy)
        cmd = [sys.executable, str(py_copy)] + common_args

    creationflags = (0x00000008 | 0x00000200) if os.name == "nt" else 0
    subprocess.Popen(cmd, cwd=str(run_dir), creationflags=creationflags)
    logger.info("Launched detached updater helper: %s", cmd[0])
    return installer_path


def consume_pending_update_result(
    result_path: Optional[Path] = None,
    current_version: str = VERSION,
) -> Optional[UpdateCompletionResult]:
    """Read and clear update_result.json after restart, verifying installed version and cleaning temp files."""
    rp = result_path or get_update_result_path()
    if not rp.exists():
        return None
    try:
        data = json.loads(rp.read_text(encoding="utf-8"))
    except Exception:
        rp.unlink(missing_ok=True)
        return None
    rp.unlink(missing_ok=True)

    status = str(data.get("status", "failed"))
    if status not in ("success", "cancelled", "failed"):
        status = "failed"
    new_ver = str(data.get("new_version", ""))
    cur_v = parse_semver(current_version)
    new_v = parse_semver(new_ver)
    ver_ok = bool(cur_v is not None and new_v is not None and cur_v >= new_v)

    inst_path = str(data.get("installer_path", ""))
    if status == "success" and ver_ok and inst_path:
        # Clean up verified installer after successful upgrade (keep on failure for Retry!)
        try:
            Path(inst_path).unlink(missing_ok=True)
        except Exception:
            pass

    if status == "success" and not ver_ok:
        status = "failed"
        msg = (
            f"Installer selesai, namun versi terpasang masih {current_version} (target: {new_ver}). "
            "Silakan coba ulang instalasi."
        )
    else:
        msg = str(data.get("message", ""))

    return UpdateCompletionResult(
        status=status,  # type: ignore[arg-type]
        exit_code=int(data.get("exit_code", -1)),
        message=msg,
        previous_version=str(data.get("previous_version", "")),
        new_version=new_ver,
        installer_path=inst_path,
        release_notes=str(data.get("release_notes", "")),
        log_path=str(data.get("log_path", str(get_update_log_path()))),
        timestamp_utc=str(data.get("timestamp_utc", "")),
        version_verified=ver_ok,
    )


def launch_verified_installer(installer_path: Path) -> None:
    """Launch verified interactive Inno Setup installer safely on Windows (UAC compatible)."""
    if not installer_path.exists():
        raise FileNotFoundError(f"Installer tidak ditemukan: {installer_path}")
    if os.name == "nt":
        os.startfile(str(installer_path))  # Honors UAC elevation manifest cleanly
    else:
        subprocess.Popen([str(installer_path)])


class UpdateCheckSignals(QObject):
    finished = Signal(object)  # UpdateCheckResult


class UpdateCheckWorker(QRunnable):
    def __init__(self, channel: str = "Stable") -> None:
        super().__init__()
        self.channel = channel
        self.signals = UpdateCheckSignals()

    def run(self) -> None:
        res = fetch_github_releases(self.channel)
        try:
            self.signals.finished.emit(res)
        except RuntimeError:
            pass


class UpdateDownloadSignals(QObject):
    progress = Signal(int, int)
    progress_detailed = Signal(int, int, float, float)  # downloaded, total, speed_bps, eta_sec
    verifying = Signal()
    finished = Signal(str, str)  # installer_path, verified_sha256
    failed = Signal(str)


class UpdateDownloadWorker(QRunnable):
    def __init__(self, release: UpdateReleaseInfo, dest_dir: Optional[Path] = None) -> None:
        super().__init__()
        self.release = release
        self.dest_dir = dest_dir
        self._cancelled = False
        self.signals = UpdateDownloadSignals()

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            out = download_and_verify_installer(
                self.release,
                progress_cb=lambda d, t: self._safe_emit(self.signals.progress, d, t),
                detailed_progress_cb=lambda d, t, s, e: self._safe_emit(
                    self.signals.progress_detailed, d, t, s, e
                ),
                cancel_flag=lambda: self._cancelled,
                dest_dir=self.dest_dir,
            )
            verified_sha = compute_file_sha256(out)
            self._safe_emit(self.signals.finished, str(out), verified_sha)
        except Exception as exc:
            self._safe_emit(self.signals.failed, str(exc))

    @staticmethod
    def _safe_emit(sig, *args) -> None:
        try:
            sig.emit(*args)
        except RuntimeError:
            pass
