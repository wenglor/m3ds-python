"""
Unit tests for the data models and ctypes structures, and get_device_info mapping (no hardware).
"""
from __future__ import annotations

import types
from ctypes import sizeof

import pytest

from PyM3DS import LowLevelException, SensorInfo, SensorRetcode
from PyM3DS._common.utils import _decode
from PyM3DS.m3ds import sdkutils
from PyM3DS.m3ds.sdkutils import get_device_info, update_device_list
from PyM3DS.m3ds.structures import ComponentInfo, DeviceInfo


def test_component_info_sets_struct_size_and_repr():
    info = ComponentInfo()
    assert info.struct_size == sizeof(ComponentInfo)
    assert repr(info).startswith("ComponentInfo(")


def test_device_info_struct_size_and_field_encoding():
    di = DeviceInfo(serial_number="SER123", article_number="M3DS217", ip="192.0.2.5")
    assert di.struct_size == sizeof(DeviceInfo)
    assert _decode(di.serial_number) == "SER123"
    assert _decode(di.article_number) == "M3DS217"
    assert _decode(di.ip) == "192.0.2.5"


def test_device_info_repr_is_safe():
    assert repr(DeviceInfo()).startswith("DeviceInfo(")


def test_sensor_info_dataclass_fields():
    si = SensorInfo(
        serial_number="001007", article_number="M3DS217", mac="54:4A:05:0A:3E:EF",
        ip="192.0.2.5", netmask="255.255.255.0", gateway="192.0.2.1",
        device_type="3D Sensor", device_state="ACTIVE", firmware_version="1.0.0",
        hardware_version="1.0", user_defined_name="", connected_to="", authentication=False,
    )
    assert si.serial_number == "001007"
    assert si.article_number == "M3DS217"
    assert si.authentication is False


def test_get_device_info_returns_sensor_info(monkeypatch):
    monkeypatch.setattr(
        sdkutils, "lib",
        types.SimpleNamespace(Sensor3D_GetDeviceInfo=lambda index, ptr: SensorRetcode.OK.value),
    )
    result = get_device_info(0)
    assert isinstance(result, SensorInfo)
    assert result.authentication is False


def test_get_device_info_raises_on_error(monkeypatch):
    monkeypatch.setattr(
        sdkutils, "lib",
        types.SimpleNamespace(Sensor3D_GetDeviceInfo=lambda index, ptr: SensorRetcode.TIMEOUT.value),
    )
    with pytest.raises(LowLevelException):
        get_device_info(0)


def test_update_device_list_returns_count(monkeypatch):
    monkeypatch.setattr(
        sdkutils, "lib",
        types.SimpleNamespace(Sensor3D_UpdateDeviceList=lambda ptr: SensorRetcode.OK.value),
    )
    assert update_device_list() == 0


def test_update_device_list_raises_on_error(monkeypatch):
    monkeypatch.setattr(
        sdkutils, "lib",
        types.SimpleNamespace(Sensor3D_UpdateDeviceList=lambda ptr: SensorRetcode.TIMEOUT.value),
    )
    with pytest.raises(LowLevelException):
        update_device_list()
