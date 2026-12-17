"""Regression tests for the optional read-only device agent.

These tests run without network, credentials, or a paired machine.
"""
from pathlib import Path

import pytest

from device.agent import safe_stat


def test_read_only_stat_within_authorized_root(tmp_path):
    root = tmp_path / "allowed"
    root.mkdir()
    target = root / "report.txt"
    target.write_text("test", encoding="utf-8")
    result = safe_stat({"docs": str(root)}, "docs", "report.txt")
    assert result["size"] == 4
    assert result["directory"] is False
    assert isinstance(result["modified"], float)


@pytest.mark.parametrize(
    "relative",
    ["", "../secret.txt", "sub/../../secret.txt", "/etc/passwd",
     r"C:\\Windows\\win.ini", r"..\\secret.txt"],
)
def test_disallows_path_traversal_and_absolute_paths(tmp_path, relative):
    root = tmp_path / "allowed"
    root.mkdir()
    with pytest.raises((ValueError, OSError)):
        safe_stat({"docs": str(root)}, "docs", relative)


def test_unknown_root_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        safe_stat({"docs": str(tmp_path)}, "other", "report.txt")


def test_external_symlink_is_rejected(tmp_path):
    root = tmp_path / "allowed"
    root.mkdir()
    outside = tmp_path / "private.txt"
    outside.write_text("private", encoding="utf-8")
    link = root / "escape.txt"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation is unavailable")
    with pytest.raises(ValueError):
        safe_stat({"docs": str(root)}, "docs", "escape.txt")


def test_internal_symlink_is_allowed(tmp_path):
    root = tmp_path / "allowed"
    root.mkdir()
    target = root / "report.txt"
    target.write_text("ok", encoding="utf-8")
    link = root / "alias.txt"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation is unavailable")
    assert safe_stat({"docs": str(root)}, "docs", "alias.txt")["size"] == 2
