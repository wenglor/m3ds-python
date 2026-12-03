"""
Unit tests for the native-library loading logic in _sdk: the core-version check,
the platform guard, and the bundled/override resolution order (no hardware).
"""
from __future__ import annotations

import types
from pathlib import Path

import pytest
from packaging.version import Version

from PyM3DS import library_path
from PyM3DS.m3ds import _sdk


def _version_lib(version_bytes: bytes, code: int = 0):
    """
    A fake library whose Sensor3D_GetVersion writes `version_bytes` and returns `code`.
    """
    def get_version(buffer, size):
        buffer.value = version_bytes
        return code

    return types.SimpleNamespace(Sensor3D_GetVersion=get_version)


def test_min_core_version_constant():
    assert _sdk.MIN_CORE_VERSION == Version("1.0.0")


def test_core_version_too_old_raises_clear_error(monkeypatch):
    monkeypatch.setattr(_sdk, "MIN_CORE_VERSION", Version("2.0.0"))
    with pytest.raises(RuntimeError) as exc:
        _sdk._check_core_version(_version_lib(b"1.0.0"), Path("some/core.dll"))
    msg = str(exc.value)
    assert ">= 2.0.0" in msg and "found 1.0.0" in msg and "core.dll" in msg


def test_core_version_new_enough_passes(monkeypatch):
    monkeypatch.setattr(_sdk, "MIN_CORE_VERSION", Version("2.0.0"))
    _sdk._check_core_version(_version_lib(b"2.0.0"), Path("core.dll"))  # no raise


def test_unparseable_version_is_tolerated(monkeypatch):
    monkeypatch.setattr(_sdk, "MIN_CORE_VERSION", Version("2.0.0"))
    _sdk._check_core_version(_version_lib(b"not.a.version"), Path("core.dll"))  # no raise


def test_version_read_error_raises():
    with pytest.raises(RuntimeError, match="Could not read"):
        _sdk._check_core_version(_version_lib(b"", code=-3), Path("core.dll"))


# ---- platform guard / resolution order ----------------------------------------

def test_vendor_path_none_for_unsupported_platform(monkeypatch):
    monkeypatch.setattr(_sdk, "detect_target_platform", lambda: "win32")
    assert _sdk._vendor_dll_path() is None


def test_resolve_raises_on_unsupported_platform(monkeypatch):
    monkeypatch.setattr(_sdk, "detect_target_platform", lambda: "win32")
    monkeypatch.delenv(_sdk._LIBRARY_PATH_ENV, raising=False)
    with pytest.raises(RuntimeError, match="win32"):
        _sdk._resolve_library_path()


def test_resolve_uses_override_when_no_bundle(monkeypatch, tmp_path):
    monkeypatch.setattr(_sdk, "detect_target_platform", lambda: "win32")
    fake_lib = tmp_path / "libSensor3D.so"
    fake_lib.write_bytes(b"\x00")
    monkeypatch.setenv(_sdk._LIBRARY_PATH_ENV, str(fake_lib))
    assert _sdk._resolve_library_path() == fake_lib


def test_resolve_override_missing_file_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(_sdk, "detect_target_platform", lambda: "win32")
    monkeypatch.setenv(_sdk._LIBRARY_PATH_ENV, str(tmp_path / "nope.so"))
    with pytest.raises(FileNotFoundError):
        _sdk._resolve_library_path()


def test_bundled_is_preferred_on_supported_platform(monkeypatch):
    # On any platform that ships a bundled binary, that binary is preferred.
    bundled_name = _sdk._BINARY_NAMES.get(_sdk.detect_target_platform())
    if bundled_name is None:
        pytest.skip("no bundled core library for this platform")
    if not _sdk._vendor_dll_path().is_file():
        pytest.skip("no bundled core library in a source checkout (only CI-built wheels vendor one)")
    monkeypatch.delenv(_sdk._LIBRARY_PATH_ENV, raising=False)
    resolved = _sdk._resolve_library_path()
    assert resolved.is_file() and resolved.name == bundled_name


def test_library_path_points_at_loaded_core():
    bundled_name = _sdk._BINARY_NAMES[_sdk.detect_target_platform()]
    assert bundled_name in library_path()


def test_registry_has_no_version_range_and_everything_is_bound():
    from PyM3DS.m3ds.api_registry import CONSTANTS, FUNCTIONS
    for entry in (*FUNCTIONS.values(), *CONSTANTS.values()):
        assert "min_version" not in entry and "max_version" not in entry
    for name, info in FUNCTIONS.items():
        assert getattr(_sdk.lib, name).restype is info["restype"]
    for name in CONSTANTS:
        assert hasattr(_sdk.lib, name)


# ---- exact platform detection ---------------------------------------------------

def _fake_platform(monkeypatch, system: str, machine: str, pointer_size: int) -> None:
    from PyM3DS._common import platform_target
    monkeypatch.setattr(platform_target.platform, "system", lambda: system)
    monkeypatch.setattr(platform_target.platform, "machine", lambda: machine)
    monkeypatch.setattr(platform_target.struct, "calcsize", lambda fmt: pointer_size)


@pytest.mark.parametrize("system, machine, pointer_size, expected", [
    ("Windows", "AMD64", 8, "win_amd64"),
    ("Windows", "AMD64", 4, "win32"),          # 32-bit Python on 64-bit Windows
    ("Windows", "x86", 4, "win32"),
    ("Windows", "ARM64", 8, "win_arm64"),
    ("Linux", "x86_64", 8, "manylinux_x86_64"),
    ("Linux", "x86_64", 4, "linux_i686"),      # 32-bit Python on 64-bit Linux
    ("Linux", "aarch64", 8, "linux_aarch64"),
    ("Linux", "armv7l", 4, "linux_armv7l"),
    ("Darwin", "arm64", 8, "macos_arm64"),
    ("Darwin", "x86_64", 8, "macos_x86_64"),
    ("FreeBSD", "amd64", 8, "freebsd_x86_64"),
])
def test_detect_target_platform_matrix(monkeypatch, system, machine, pointer_size, expected):
    from PyM3DS._common.platform_target import detect_target_platform
    _fake_platform(monkeypatch, system, machine, pointer_size)
    assert detect_target_platform() == expected


@pytest.mark.parametrize("system, machine, pointer_size, name", [
    ("Windows", "AMD64", 4, "win32"),
    ("Windows", "ARM64", 8, "win_arm64"),
    ("Linux", "aarch64", 8, "linux_aarch64"),
    ("Darwin", "arm64", 8, "macos_arm64"),
])
def test_unsupported_platform_one_clear_error(monkeypatch, system, machine, pointer_size, name):
    _fake_platform(monkeypatch, system, machine, pointer_size)
    monkeypatch.delenv(_sdk._LIBRARY_PATH_ENV, raising=False)
    with pytest.raises(RuntimeError) as excinfo:
        _sdk._resolve_library_path()
    message = str(excinfo.value)
    assert f"({name})" in message
    assert "manylinux_x86_64" in message and "win_amd64" in message


@pytest.mark.parametrize("system, machine, pointer_size", [
    ("Windows", "AMD64", 4),
    ("Darwin", "arm64", 8),
])
def test_unsupported_platform_honours_library_path(monkeypatch, tmp_path, system, machine, pointer_size):
    _fake_platform(monkeypatch, system, machine, pointer_size)
    core = tmp_path / "libSensor3D.dylib"
    core.write_bytes(b"\x00")
    monkeypatch.setenv(_sdk._LIBRARY_PATH_ENV, str(core))
    assert _sdk._resolve_library_path() == core
