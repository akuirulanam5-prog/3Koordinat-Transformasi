"""Comprehensive 20-scenario Mock & Integration Test Suite for QELHORA Self-Update System."""

from __future__ import annotations

import hashlib
import io
import json
import urllib.error
from pathlib import Path
from unittest.mock import patch

import pytest

from kbs.services.settings import SettingsManager
from kbs.services.updater import (
    UpdateReleaseInfo,
    compute_file_sha256,
    consume_pending_update_result,
    download_and_verify_installer,
    evaluate_release_payload,
    fetch_github_releases,
    prepare_and_launch_self_update,
    should_auto_check,
)
from kbs.ui.dialogs.update_dialog import (
    UpdateCompletedDialog,
    UpdateDialog,
    UpdateRecoveryDialog,
)
from kbs.updater_helper import main as updater_helper_main


def _make_release(
    tag: str,
    *,
    draft: bool = False,
    prerelease: bool = False,
    exe_name: str = "QELHORA-Setup-2.4.0.exe",
    exe_url: str = "https://github.com/akuirulanam5-prog/Koordinat/releases/download/v2.4.0/QELHORA-Setup-2.4.0.exe",
    size: int = 1024,
    digest: str = "",
    checksum_url: str = "",
) -> dict:
    assets = []
    if exe_name:
        a = {"name": exe_name, "browser_download_url": exe_url, "size": size}
        if digest:
            a["digest"] = digest
        assets.append(a)
    if checksum_url:
        assets.append({"name": f"{exe_name}.sha256", "browser_download_url": checksum_url, "size": 90})
    return {
        "tag_name": tag,
        "name": f"QELHORA {tag}",
        "draft": draft,
        "prerelease": prerelease,
        "published_at": "2026-12-10T08:00:00Z",
        "body": "### What's New\n- Automatic startup update check\n- In-app self-update with QELHORA-Updater.exe",
        "html_url": f"https://github.com/akuirulanam5-prog/Koordinat/releases/tag/{tag}",
        "assets": assets,
    }


def test_scenarios_1_to_9_version_channel_and_api_errors():
    # 1. No update available (same version)
    r1 = evaluate_release_payload(_make_release("v2.3.0"), "2.3.0", "Stable")
    assert r1.status == "up_to_date"

    # 2 & 3. Update available (newer stable release)
    r2 = evaluate_release_payload(_make_release("v2.4.0"), "2.3.0", "Stable")
    assert r2.status == "update_available" and r2.release is not None and r2.release.version == "2.4.0"

    # 4. Beta release picked on Beta channel, ignored on Stable channel
    beta_list = [_make_release("v2.3.0"), _make_release("v2.4.0-beta.1", prerelease=True)]
    assert evaluate_release_payload(beta_list, "2.3.0", "Stable").status == "up_to_date"
    rb = evaluate_release_payload(beta_list, "2.3.0", "Beta")
    assert rb.status == "update_available" and rb.release is not None and rb.release.prerelease

    # 5. Draft release ignored
    assert evaluate_release_payload([_make_release("v9.0.0", draft=True)], "2.3.0", "Stable").status == "no_release"

    # 6. Invalid version
    assert evaluate_release_payload(_make_release("not-a-semver"), "2.3.0", "Stable").status == "no_release"
    assert evaluate_release_payload(_make_release("v2.4.0"), "bad-local", "Stable").status == "check_failed"

    # 7. No internet
    def _offline(_u, _t):
        raise urllib.error.URLError("offline")
    assert fetch_github_releases("Stable", fetcher=_offline).status == "no_internet"

    # 8. API timeout
    def _timeout(_u, _t):
        raise TimeoutError("timed out")
    assert fetch_github_releases("Stable", fetcher=_timeout).status == "no_internet"

    # 9. Rate limit (HTTP 403 / 429)
    def _ratelimit(u, _t):
        raise urllib.error.HTTPError(u, 403, "rate limit", {}, None)
    assert fetch_github_releases("Stable", fetcher=_ratelimit).status == "rate_limited"

    # Startup frequency checks on EVERY new session (no 24h block!)
    assert should_auto_check("startup", "2026-12-10T07:59:59Z") is True
    assert should_auto_check("disabled", "") is False


def test_scenarios_10_to_16_download_integrity_cancel_and_permissions(tmp_path: Path):
    payload_bytes = b"MZ" + b"QELHORA-MOCK-INSTALLER-PAYLOAD" * 64
    good_sha = hashlib.sha256(payload_bytes).hexdigest()
    bad_sha = "0" * 64

    # 10. Installer asset missing
    rel_missing = UpdateReleaseInfo(
        "2.4.0", "v2.4.0", "QELHORA 2.4.0", "2026-12-10", "notes", "https://github.com/a/b",
        False, "", "", 0, good_sha, "",
    )
    with pytest.raises(RuntimeError, match="tidak ditemukan"):
        download_and_verify_installer(rel_missing, dest_dir=tmp_path)

    class _FakeResp:
        def __init__(self, data: bytes, interrupt_after: int = -1, status: int = 200):
            self._buf = io.BytesIO(data)
            self._interrupt_after = interrupt_after
            self._read = 0
            self.status = status
            self.headers = {"Content-Length": str(len(data))}

        def read(self, n: int = -1) -> bytes:
            if self._interrupt_after >= 0 and self._read >= self._interrupt_after:
                raise ConnectionResetError("connection reset mid-stream")
            chunk = self._buf.read(n if self._interrupt_after < 0 else min(n, 64))
            self._read += len(chunk)
            return chunk

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    rel_ok = UpdateReleaseInfo(
        "2.4.0", "v2.4.0", "QELHORA 2.4.0", "2026-12-10", "notes", "https://github.com/a/b",
        False, "QELHORA-Setup-2.4.0.exe",
        "https://github.com/akuirulanam5-prog/Koordinat/releases/download/v2.4.0/QELHORA-Setup-2.4.0.exe",
        len(payload_bytes), good_sha, "",
    )

    # 11. Download interrupted -> cleans up .part file
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload_bytes, interrupt_after=64)):
        with pytest.raises(ConnectionResetError):
            download_and_verify_installer(rel_ok, dest_dir=tmp_path)
    assert not (tmp_path / "QELHORA-Setup-2.4.0.exe.part").exists()

    # 12. Checksum mismatch -> rejects & deletes file
    rel_bad_sha = UpdateReleaseInfo(**{**rel_ok.__dict__, "expected_sha256": bad_sha})
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload_bytes)):
        with pytest.raises(RuntimeError, match="SHA-256 GAGAL"):
            download_and_verify_installer(rel_bad_sha, dest_dir=tmp_path)
    assert not (tmp_path / "QELHORA-Setup-2.4.0.exe").exists()

    # 13. Installer integrity / size mismatch failure
    rel_bad_size = UpdateReleaseInfo(**{**rel_ok.__dict__, "installer_size_bytes": len(payload_bytes) + 500})
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload_bytes)):
        with pytest.raises(RuntimeError, match="tidak sesuai metadata"):
            download_and_verify_installer(rel_bad_size, dest_dir=tmp_path)

    # 14. User cancels download
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload_bytes)):
        with pytest.raises(RuntimeError, match="dibatalkan"):
            download_and_verify_installer(rel_ok, cancel_flag=lambda: True, dest_dir=tmp_path)

    # Happy path verified download
    prog_events = []
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload_bytes)):
        out = download_and_verify_installer(
            rel_ok,
            detailed_progress_cb=lambda d, t, s, e: prog_events.append((d, t)),
            dest_dir=tmp_path,
        )
    assert out.exists() and compute_file_sha256(out) == good_sha and len(prog_events) >= 1

    # 16. Permission denied (Win32 / OSError)
    with patch("urllib.request.urlopen", side_effect=PermissionError("Access denied")):
        with pytest.raises(PermissionError):
            download_and_verify_installer(rel_ok, dest_dir=tmp_path)


def test_scenarios_15_17_18_19_20_helper_restart_recovery_and_userdata(qtbot, tmp_path: Path):
    # 20. User data in settings.json must remain untouched across update lifecycle
    settings_path = tmp_path / "settings.json"
    mgr = SettingsManager(settings_path)
    mgr.settings.theme = "light"
    mgr.settings.auto_check_updates = True
    mgr.save()

    fake_installer = tmp_path / "QELHORA-Setup-2.4.0.exe"
    fake_installer.write_bytes(b"FAKE_VERIFIED_INSTALLER")
    sha = compute_file_sha256(fake_installer)
    fake_exe = tmp_path / "QELHORA.exe"
    fake_exe.write_bytes(b"FAKE_EXE")
    res_file = tmp_path / "update_result.json"
    log_file = tmp_path / "updater.log"

    # 15. User cancels installation (Inno Setup exit code 2 / UAC 1223)
    with patch("kbs.updater_helper.launch_installer_and_wait", return_value=2):
        rc = updater_helper_main([
            "--pid", "0", "--installer", str(fake_installer), "--sha256", sha,
            "--prev-version", "2.3.0", "--new-version", "2.4.0",
            "--target-exe", str(fake_exe), "--result-file", str(res_file), "--log-file", str(log_file),
        ])
    assert rc == 1
    c_cancel = consume_pending_update_result(res_file, current_version="2.3.0")
    assert c_cancel is not None and c_cancel.status == "cancelled"
    assert fake_installer.exists()  # kept for retry

    # 18. Installation failed -> Recovery dialog renders cleanly
    with patch("kbs.updater_helper.launch_installer_and_wait", return_value=7):
        rc = updater_helper_main([
            "--pid", "0", "--installer", str(fake_installer), "--sha256", sha,
            "--prev-version", "2.3.0", "--new-version", "2.4.0",
            "--target-exe", str(fake_exe), "--result-file", str(res_file), "--log-file", str(log_file),
        ])
    assert rc == 1
    c_fail = consume_pending_update_result(res_file, current_version="2.3.0")
    assert c_fail is not None and c_fail.status == "failed" and c_fail.exit_code == 7
    dlg_rec = UpdateRecoveryDialog(c_fail, mgr)
    qtbot.addWidget(dlg_rec)

    # 17 & 19. Installation successful + Application restart + Post-update popup + cleanup
    launched_cmds = []
    with patch("kbs.updater_helper.launch_installer_and_wait", return_value=0), \
         patch("subprocess.Popen", side_effect=lambda cmd, **kw: launched_cmds.append(cmd)):
        rc = updater_helper_main([
            "--pid", "0", "--installer", str(fake_installer), "--sha256", sha,
            "--prev-version", "2.3.0", "--new-version", "2.4.0",
            "--target-exe", str(fake_exe), "--result-file", str(res_file), "--log-file", str(log_file),
            "--restart",
        ])
    assert rc == 0
    assert len(launched_cmds) == 1 and str(fake_exe) in launched_cmds[0]

    c_ok = consume_pending_update_result(res_file, current_version="2.4.0")
    assert c_ok is not None and c_ok.status == "success" and c_ok.version_verified is True
    assert not fake_installer.exists()  # cleaned up after verified success
    dlg_ok = UpdateCompletedDialog(c_ok)
    qtbot.addWidget(dlg_ok)

    # Popup dialog in startup popup_mode renders cleanly
    mock_res = evaluate_release_payload(_make_release("v2.4.0", digest=f"sha256:{sha}"), "2.3.0", "Stable")
    dlg_pop = UpdateDialog(mgr, preloaded_result=mock_res, popup_mode=True)
    qtbot.addWidget(dlg_pop)
    assert dlg_pop.btn_download.text() == "Update Now"

    # Verify user settings completely preserved
    mgr_after = SettingsManager(settings_path)
    assert mgr_after.settings.theme == "light"
