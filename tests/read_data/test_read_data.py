"""
Unit tests for M3DS.read_data guards/delegation and M3DSIO.read_data (no hardware).
"""
from __future__ import annotations

import types

import pytest

from PyM3DS import InvalidCommandTypeException, NotConnectedException
from PyM3DS.m3ds._io import M3DSIO

from conftest import FakeConnection, RecordingIO


def test_read_data_requires_connection(sensor):
    sensor._connection = FakeConnection(handle=None)
    with pytest.raises(NotConnectedException):
        sensor.read_data("GetExposureTime")


def test_read_data_rejects_non_str(sensor):
    sensor._connection = FakeConnection(handle=True)
    sensor._io = RecordingIO()
    with pytest.raises(InvalidCommandTypeException):
        sensor.read_data(123)  # type: ignore[arg-type]


def test_read_data_delegates_and_returns_bytes(sensor):
    sensor._connection = FakeConnection(handle=True)
    io = RecordingIO(read_return=b"19999")
    sensor._io = io
    result = sensor.read_data("GetExposureTime")
    assert result == b"19999"
    assert io.read_calls == ["GetExposureTime"]


# ---- M3DSIO.read_data (ctypes layer, faked lib) --------------------------------

def test_io_read_data_requires_connection():
    io = M3DSIO(FakeConnection(handle=None))
    with pytest.raises(NotConnectedException):
        io.read_data("GetExposureTime")


def test_io_read_data_returns_buffer_value():
    io = M3DSIO(FakeConnection(handle=True))

    def fake_read(handle, cmd_buf, read_buf, size):
        read_buf.value = b"42"
        return 0  # WE_OK

    io._lib = types.SimpleNamespace(Sensor3D_ReadData=fake_read)
    assert io.read_data("GetExposureTime") == b"42"
