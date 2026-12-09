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
import json
import logging
import os
import shutil
import subprocess
import tempfile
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
    GITHUB_API_ALL_RELEASES,
    GITHUB_API_LATEST_RELEASE,
    GITHUB_RELEASES_URL,
    INSTALLER_PREFIX,
    PRODUCT_NAME,
    VERSION,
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
    if frequency in ("manual", "disabled"):
        return False
    if frequency == "startup":
        return True
    # default '24h'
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


def download_and_verify_installer(
    release: UpdateReleaseInfo,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    cancel_flag: Optional[Callable[[], bool]] = None,
    dest_dir: Optional[Path] = None,
    timeout_sec: float = 30.0,
) -> Path:
    """Download installer over trusted HTTPS and enforce mandatory SHA-256 verification."""
    if not release.installer_url or not release.installer_name:
        raise RuntimeError("Asset installer Windows (.exe) tidak ditemukan pada rilis ini.")
    if not is_trusted_https_url(release.installer_url):
        raise RuntimeError("URL unduhan ditolak karena bukan berasal dari domain HTTPS GitHub resmi.")

    # Resolve expected SHA-256 (either from release metadata digest or companion .sha256 file)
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

    target_dir = dest_dir or (Path(tempfile.gettempdir()) / "QELHORA_Updates")
    target_dir.mkdir(parents=True, exist_ok=True)

    # Check free disk space (require at least 2x installer size or 250 MB)
    need_bytes = max(release.installer_size_bytes * 2, 250 * 1024 * 1024)
    free_bytes = shutil.disk_usage(str(target_dir)).free
    if free_bytes < need_bytes:
        raise RuntimeError("Ruang penyimpanan disk sementara tidak mencukupi untuk mengunduh pembaruan.")

    dest_file = target_dir / release.installer_name
    part_file = target_dir / (release.installer_name + ".part")

    req = urllib.request.Request(release.installer_url, headers={"User-Agent": f"{PRODUCT_NAME}/{VERSION}"})
    downloaded = 0
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp, part_file.open("wb") as fp:
        total = int(resp.headers.get("Content-Length") or release.installer_size_bytes or 0)
        while True:
            if cancel_flag and cancel_flag():
                fp.close()
                part_file.unlink(missing_ok=True)
                raise RuntimeError("Unduhan dibatalkan oleh pengguna.")
            chunk = resp.read(128 * 1024)
            if not chunk:
                break
            fp.write(chunk)
            downloaded += len(chunk)
            if progress_cb:
                progress_cb(downloaded, total)

    if not verify_file_sha256(part_file, expected_hash):
        part_file.unlink(missing_ok=True)
        raise RuntimeError("Verifikasi SHA-256 GAGAL (checksum tidak cocok). Berkas dihapus demi keamanan.")

    if dest_file.exists():
        dest_file.unlink()
    part_file.rename(dest_file)
    logger.info("Verified installer SHA-256 OK: %s", dest_file)
    return dest_file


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
        self.signals.finished.emit(res)


class UpdateDownloadSignals(QObject):
    progress = Signal(int, int)
    finished = Signal(str)
    failed = Signal(str)


class UpdateDownloadWorker(QRunnable):
    def __init__(self, release: UpdateReleaseInfo) -> None:
        super().__init__()
        self.release = release
        self._cancelled = False
        self.signals = UpdateDownloadSignals()

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            out = download_and_verify_installer(
                self.release,
                progress_cb=lambda d, t: self.signals.progress.emit(d, t),
                cancel_flag=lambda: self._cancelled,
            )
            self.signals.finished.emit(str(out))
        except Exception as exc:
            self.signals.failed.emit(str(exc))
