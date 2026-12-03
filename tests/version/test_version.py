"""
Unit tests for the version helpers: package version and the SDK dll_version (no hardware).
"""
from __future__ import annotations

import types

import pytest

import PyM3DS
from PyM3DS import LowLevelException, SensorRetcode, dll_version
from PyM3DS._common.utils import get_version


def test_get_version_matches_dunder():
    version = get_version()
    assert isinstance(version, str) and version
    assert PyM3DS.__version__ == version


def test_dll_version_decodes_buffer(monkeypatch):
    def fake_get_version(buffer, size):
        buffer.value = b"1.2.3"
        return SensorRetcode.OK.value

    monkeypatch.setattr("PyM3DS.m3ds.sdkutils.lib",
                        types.SimpleNamespace(Sensor3D_GetVersion=fake_get_version))
    assert dll_version() == "1.2.3"


def test_dll_version_raises_on_error(monkeypatch):
    monkeypatch.setattr(
        "PyM3DS.m3ds.sdkutils.lib",
        types.SimpleNamespace(Sensor3D_GetVersion=lambda buffer, size: SensorRetcode.TIMEOUT.value),
    )
    with pytest.raises(LowLevelException):
        dll_version()
