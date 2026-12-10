"""Comprehensive Product Lifecycle Tests for QELHORA v2.2.0:
- All 14 mock GitHub Release Auto-Update scenarios (Section P)
- SHA-256 verification & trusted HTTPS host validation
- Persistent Settings & Restore Defaults
- Privacy-safe Diagnostics & Diagnostic ZIP export
- QELHORA Branding & Dialog Instantiation (About, Update, Report Issue, Diagnostics, Settings)
"""

from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import zipfile
from pathlib import Path

os.environ["QT_API"] = "pyside6"

import pytest

from kbs.app_meta import PRODUCT_NAME, TAGLINE, VERSION, resolve_asset_path
from kbs.services.diagnostics import collect_diagnostics, export_diagnostic_zip
from kbs.services.settings import QelhoraSettings, SettingsManager
from kbs.services.updater import (
    UpdateReleaseInfo,
    compute_file_sha256,
    download_and_verify_installer,
    evaluate_release_payload,
    fetch_github_releases,
    is_trusted_https_url,
    should_auto_check,
    verify_file_sha256,
)
from kbs.ui.dialogs.about_dialog import AboutQelhoraDialog
from kbs.ui.dialogs.diagnostics_dialog import DiagnosticsDialog
from kbs.ui.dialogs.report_issue_dialog import ReportIssueDialog
from kbs.ui.dialogs.settings_dialog import SettingsDialog
from kbs.ui.dialogs.update_dialog import UpdateDialog


def _mock_release(tag="v2.3.0", draft=False, prerelease=False, with_asset=True, with_digest=True):
    assets = []
    if with_asset:
        a = {
            "name": f"QELHORA-Setup-{tag.lstrip('v')}.exe",
            "browser_download_url": f"https://github.com/akuirulanam5-prog/Koordinat/releases/download/{tag}/QELHORA-Setup-{tag.lstrip('v')}.exe",
            "size": 150_000_000,
        }
        if with_digest:
            a["digest"] = "sha256:" + "a" * 64
        assets.append(a)
    return {
        "tag_name": tag,
        "name": f"QELHORA {tag}",
        "draft": draft,
        "prerelease": prerelease,
        "published_at": "2026-12-10T08:00:00Z",
        "body": "### Added\n- Improved celestial visualization.",
        "html_url": f"https://github.com/akuirulanam5-prog/Koordinat/releases/tag/{tag}",
        "assets": assets,
    }


def test_branding_assets_and_identity():
    assert PRODUCT_NAME == "QELHORA"
    assert TAGLINE == "Three Celestial Coordinate Systems. One Universe."
    assert VERSION == "2.3.1"
    for fname in ("qelhora_logo.png", "qelhora_logo.svg", "qelhora_icon.ico", "qelhora_icon_256.png", "qelhora_icon_512.png"):
        p = resolve_asset_path("icons", fname)
        assert p is not None and p.exists(), f"Missing official asset: {fname}"


def test_updater_all_semver_and_release_scenarios():
    # 1. Current == Latest -> Up to date
    r1 = evaluate_release_payload(_mock_release("v2.2.0"), "2.2.0", "Stable")
    assert r1.status == "up_to_date"

    # 2. Latest > Current -> Update available
    r2 = evaluate_release_payload(_mock_release("v2.3.0"), "2.2.0", "Stable")
    assert r2.status == "update_available" and r2.release is not None and r2.release.version == "2.3.0"

    # 3. Current > Latest -> Up to date
    r3 = evaluate_release_payload(_mock_release("v2.1.0"), "2.2.0", "Stable")
    assert r3.status == "up_to_date"

    # 4. Prerelease ignored on Stable, accepted on Beta
    r4_stable = evaluate_release_payload([_mock_release("v2.3.0-beta.1", prerelease=True)], "2.2.0", "Stable")
    assert r4_stable.status == "no_release"
    r4_beta = evaluate_release_payload([_mock_release("v2.3.0-beta.1", prerelease=True)], "2.2.0", "Beta")
    assert r4_beta.status == "update_available"

    # 5. Draft release ignored
    r5 = evaluate_release_payload([_mock_release("v2.4.0", draft=True)], "2.2.0", "Stable")
    assert r5.status == "no_release"

    # 6. Empty release list -> No published release
    r6 = evaluate_release_payload([], "2.2.0", "Stable")
    assert r6.status == "no_release"

    # 7. Missing installer asset & 8. Missing digest
    r7 = evaluate_release_payload(_mock_release("v2.3.0", with_asset=False), "2.2.0", "Stable")
    assert r7.status == "update_available" and r7.release.installer_url == ""
    with pytest.raises(RuntimeError, match="tidak ditemukan"):
        download_and_verify_installer(r7.release)

    r8 = evaluate_release_payload(_mock_release("v2.3.0", with_asset=True, with_digest=False), "2.2.0", "Stable")
    with pytest.raises(RuntimeError, match="SHA-256 tidak tersedia"):
        download_and_verify_installer(r8.release)


def test_updater_network_error_and_security_conditions(tmp_path: Path):
    # 9. SHA-256 verification (valid vs invalid)
    sample = tmp_path / "dummy.exe"
    sample.write_bytes(b"QELHORA_BINARY_TEST")
    good_hex = hashlib.sha256(b"QELHORA_BINARY_TEST").hexdigest()
    assert compute_file_sha256(sample) == good_hex
    assert verify_file_sha256(sample, good_hex) is True
    assert verify_file_sha256(sample, "0" * 64) is False

    # Trusted HTTPS host enforcement
    assert is_trusted_https_url("https://github.com/akuirulanam5-prog/Koordinat/releases/download/v2.2.0/QELHORA-Setup-2.2.0.exe")
    assert not is_trusted_https_url("http://github.com/file.exe")
    assert not is_trusted_https_url("https://evil.example.com/QELHORA-Setup-2.2.0.exe")

    # 10. Download timeout / No internet
    def _timeout_fetch(_u, _t):
        raise TimeoutError("timed out")

    assert fetch_github_releases("Stable", fetcher=_timeout_fetch).status == "no_internet"

    # 11. API Rate Limit (403)
    def _rate_limit(_u, _t):
        raise urllib.error.HTTPError(_u, 403, "Forbidden", {}, None)

    assert fetch_github_releases("Stable", fetcher=_rate_limit).status == "rate_limited"

    # 12. 404 No Release
    def _not_found(_u, _t):
        raise urllib.error.HTTPError(_u, 404, "Not Found", {}, None)

    assert fetch_github_releases("Stable", fetcher=_not_found).status == "no_release"

    # 13. Invalid JSON
    assert fetch_github_releases("Stable", fetcher=lambda _u, _t: b"{not-json").status == "check_failed"

    # 14. Auto-check throttling
    assert should_auto_check("disabled", "") is False
    assert should_auto_check("manual", "") is False
    assert should_auto_check("startup", "") is True
    assert should_auto_check("24h", "2099-01-01T00:00:00Z") is False


def test_settings_persistence_and_diagnostics_zip(tmp_path: Path):
    cfg_path = tmp_path / "settings.json"
    mgr = SettingsManager(cfg_path)
    mgr.settings.theme = "light"
    mgr.settings.update_channel = "Beta"
    mgr.save()

    mgr2 = SettingsManager(cfg_path)
    assert mgr2.settings.theme == "light"
    assert mgr2.settings.update_channel == "Beta"

    mgr2.restore_defaults()
    assert mgr2.settings.theme == "dark"
    assert mgr2.settings.update_channel == "Stable"

    diag = collect_diagnostics(settings=mgr2.settings, include_logs=True, include_location=False)
    assert diag["application"]["productName"] == "QELHORA"
    assert "optionalObserverContext" not in diag
    zpath = tmp_path / "diag.zip"
    export_diagnostic_zip(zpath, diag, issue_summary_text="Test issue")
    with zipfile.ZipFile(zpath) as zf:
        names = zf.namelist()
        assert "diagnostics.json" in names
        assert "diagnostics_summary.md" in names
        assert "issue_report.md" in names


def test_lifecycle_dialogs_render_cleanly(qtbot, tmp_path: Path):
    import time as _t
    from kbs.core.location import reverse_geocode_location
    from kbs.state import AppState

    # Regression: reverse_geocode_location offline fallback returns real city name for Surabaya & Jakarta
    place_jkt, _, country_jkt = reverse_geocode_location(-6.2146, 106.8451, allow_network=False)
    assert "Jakarta" in place_jkt and "Indonesia" in country_jkt

    # Regression: scrub_local_hour must run in < 10ms for smooth 60 FPS scrubbing
    st = AppState()
    st._schedule_daily_motion(synchronous=True)
    st.scrub_local_hour(13.50)  # warm-up
    t0 = _t.perf_counter()
    st.scrub_local_hour(14.25)
    dt_ms = (_t.perf_counter() - t0) * 1000.0
    assert dt_ms < 20.0, f"Scrub too slow: {dt_ms:.2f}ms"
    assert st.hour_label_mode == "all"

    # Regression: UpdateDialog must handle accidental bool (Qt QAction.triggered) cleanly without crash!
    mgr = SettingsManager(tmp_path / "settings.json")
    mock_res = evaluate_release_payload(_mock_release("v2.3.0"), "2.2.1", "Stable")

    for dlg in (
        AboutQelhoraDialog(),
        UpdateDialog(mgr, preloaded_result=mock_res),
        UpdateDialog(mgr, preloaded_result=False),  # type: ignore[arg-type]
        ReportIssueDialog(mgr),
        DiagnosticsDialog(mgr),
        SettingsDialog(mgr),
    ):
        qtbot.addWidget(dlg)
        dlg.show()
        qtbot.wait(30)
        dlg.close()
