"""
Unit tests for connection state: M3DS connect/disconnect/is_connected/status purity,
and M3DSConnection's own connect guards (no hardware).
"""
from __future__ import annotations

import types

import pytest

from PyM3DS import (AlreadyConnectedException, LowLevelException,
                    SensorConnectException, SensorRetcode, SensorStatus)
from PyM3DS.m3ds._connection import M3DSConnection

from conftest import FakeConnection


# ---- M3DS-level behaviour ------------------------------------------------------

def test_is_connected_true_when_handle_and_connected(sensor):
    sensor._connection = FakeConnection(handle=True, status=SensorStatus.CONNECTED)
    assert sensor.is_connected() is True


def test_is_connected_false_without_handle(sensor):
    sensor._connection = FakeConnection(handle=None)
    assert sensor.is_connected() is False


def test_is_connected_false_when_disconnected_status(sensor):
    sensor._connection = FakeConnection(handle=True, status=SensorStatus.DISCONNECTED)
    assert sensor.is_connected() is False


def test_get_sensor_status_is_pure(sensor):
    conn = FakeConnection(handle=True, status=SensorStatus.CONNECTED)
    sensor._connection = conn
    assert sensor.get_sensor_status() == SensorStatus.CONNECTED
    # reading status must not tear the connection down
    assert conn.close_calls == 0
    assert sensor.is_connected() is True


def test_disconnect_when_not_connected_is_noop(sensor):
    sensor._connection = FakeConnection(handle=None)
    assert sensor.disconnect() is None  # no raise, no-op


def test_disconnect_then_second_call_is_noop(sensor):
    conn = FakeConnection(handle=True)
    sensor._connection = conn
    sensor.disconnect()
    assert conn.close_calls == 1
    assert conn.handle is None
    sensor.disconnect()  # idempotent
    assert conn.close_calls == 1


def test_info_reflects_handle(sensor):
    sensor._connection = FakeConnection(handle=True)
    sensor.article_number = "M3DS217"
    info = sensor.info
    assert info["connected"] is True
    assert info["ip"] == "192.0.2.1"
    assert info["article_number"] == "M3DS217"


def test_repr_safe_when_disconnected(sensor):
    sensor._connection = FakeConnection(handle=None)
    text = repr(sensor)  # must not raise
    assert text.startswith("M3DS(")
    assert "192.0.2.1" in text


_IDENTITY = {
    "GetDeviceModelName": "M3DS217",
    "GetDeviceSerialNumber": "001007",
    "GetDeviceVendorName": "wenglor",
    "GetDeviceVersion": "1.0.1",
    "GetDeviceHwID": "HW-42",
    "GetDeviceFirmwareVersion": "1.0.0",
    "GetDeviceMACAddress": "54:4a:05:0a:3e:ef",
    "GetSensorWidth": 1216,
    "GetSensorHeight": 1024,
}


def _fake_identity(sensor, monkeypatch, failing: str | None = None):
    for name, value in _IDENTITY.items():
        if name == failing:
            def _raise():
                raise LowLevelException(SensorRetcode.FEATURE_NOT_FOUND)
            monkeypatch.setattr(sensor, name, _raise)
        else:
            monkeypatch.setattr(sensor, name, lambda value=value: value)


def test_connect_caches_identity(sensor, monkeypatch):
    sensor._connection = FakeConnection(handle=None)
    _fake_identity(sensor, monkeypatch)
    sensor.connect()
    assert sensor.hardware_id == "HW-42"
    assert sensor.hardware_version == "1.0.1"
    assert sensor.mac == "54:4A:05:0A:3E:EF"
    assert (sensor.camera_width, sensor.camera_height) == (1216, 1024)
    assert sensor.info["hardware_version"] == "1.0.1"
    assert "product_version" not in sensor.info


def test_old_identity_names_are_gone(sensor):
    for name in ("hw_id", "product_version", "camera_resolution"):
        assert not hasattr(sensor, name)


def test_connect_failing_identity_read_disconnects_and_reraises(sensor, monkeypatch):
    conn = FakeConnection(handle=None)
    sensor._connection = conn
    _fake_identity(sensor, monkeypatch, failing="GetDeviceHwID")
    with pytest.raises(LowLevelException) as excinfo:
        sensor.connect()
    assert excinfo.value.return_code == SensorRetcode.FEATURE_NOT_FOUND
    assert conn.close_calls == 1
    assert sensor.is_connected() is False
    assert sensor.article_number == ""


def test_connect_failure_keeps_original_exception_when_disconnect_fails(sensor, monkeypatch):
    conn = FakeConnection(handle=None)

    def _close_fails():
        conn.close_calls += 1
        raise RuntimeError("disconnect failed")

    conn.close = _close_fails
    sensor._connection = conn
    _fake_identity(sensor, monkeypatch, failing="GetDeviceModelName")
    with pytest.raises(LowLevelException):
        sensor.connect()
    assert conn.close_calls == 1


# ---- M3DSConnection own connect guards ----------------------------------------

def _fake_lib(connect_result, status_code=SensorRetcode.OK.value):
    lib = types.SimpleNamespace()
    lib.disconnect_calls = []
    lib.Sensor3D_Connect = lambda ip, timeout: connect_result
    lib.Sensor3D_GetSensorStatus = lambda handle, status_ptr: status_code
    lib.Sensor3D_Disconnect = lambda handle: (lib.disconnect_calls.append(handle), 0)[1]
    return lib


def _make_conn(fake_lib, status=SensorStatus.CONNECTED):
    from ctypes import c_int32
    conn = M3DSConnection(b"192.0.2.1")
    conn._lib = fake_lib
    conn._status = c_int32(status.value)  # read_status reads this after the (faked) call
    return conn


def test_connect_raises_when_already_connected():
    conn = _make_conn(_fake_lib(connect_result=object()))
    conn._sensor_handle = object()  # pretend already connected
    with pytest.raises(AlreadyConnectedException):
        conn.connect()


def test_connect_raises_when_handle_null():
    conn = _make_conn(_fake_lib(connect_result=0))  # DLL returns a falsy handle
    with pytest.raises(SensorConnectException):
        conn.connect()


def test_connect_raises_and_closes_when_status_not_connected():
    fake = _fake_lib(connect_result=object())
    conn = _make_conn(fake, status=SensorStatus.DISCONNECTED)
    with pytest.raises(SensorConnectException):
        conn.connect()
    assert fake.disconnect_calls  # close() was called on the failed connect


def test_connect_success_sets_handle():
    handle = object()
    conn = _make_conn(_fake_lib(connect_result=handle), status=SensorStatus.CONNECTED)
    conn.connect()
    assert conn.handle is handle


def test_is_connected_bit_test_on_connection():
    conn = _make_conn(_fake_lib(connect_result=object()), status=SensorStatus.CONNECTED)
    conn._sensor_handle = object()
    assert conn.is_connected() is True


def test_logger_name_selects_logger():
    from PyM3DS import M3DS
    assert M3DS("192.0.2.1", logger_name="custom.m3ds")._logger.name == "custom.m3ds"


@pytest.mark.parametrize("raw", [0x5, 0x9])
def test_extra_status_bits_do_not_crash(raw, sensor):
    from ctypes import c_int32
    conn = _make_conn(_fake_lib(connect_result=object()))
    conn._status = c_int32(raw)
    conn._sensor_handle = object()

    status = conn.read_status()
    assert int(status) == raw
    assert status & SensorStatus.CONNECTED
    assert conn.is_connected() is True

    sensor._connection = conn
    assert sensor.get_sensor_status() & SensorStatus.CONNECTED
    assert sensor.is_connected() is True


def test_extra_status_bits_without_connected_bit():
    from ctypes import c_int32
    conn = _make_conn(_fake_lib(connect_result=object()))
    conn._status = c_int32(0x4)
    conn._sensor_handle = object()
    assert conn.is_connected() is False
