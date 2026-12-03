"""
Unit tests for M3DS.write_data guards/delegation and M3DSIO.write_data (no hardware).
"""
from __future__ import annotations

import types

import pytest

from PyM3DS import InvalidCommandTypeException, NotConnectedException, SensorRetcode
from PyM3DS.m3ds._io import M3DSIO

from conftest import FakeConnection, RecordingIO


def test_write_data_requires_connection(sensor):
    sensor._connection = FakeConnection(handle=None)
    with pytest.raises(NotConnectedException):
        sensor.write_data("SetExposureTime=20000")


def test_write_data_rejects_non_str(sensor):
    sensor._connection = FakeConnection(handle=True)
    sensor._io = RecordingIO()
    with pytest.raises(InvalidCommandTypeException):
        sensor.write_data(123)  # type: ignore[arg-type]


def test_write_data_delegates_and_returns_retcode(sensor):
    sensor._connection = FakeConnection(handle=True)
    io = RecordingIO()
    sensor._io = io
    result = sensor.write_data("SetExposureTime=20000")
    assert result == SensorRetcode.OK
    assert io.write_calls == [("SetExposureTime=20000", b"")]


# ---- M3DSIO.write_data (ctypes layer, faked lib) -------------------------------

def _io_with_capture(handle=True):
    io = M3DSIO(FakeConnection(handle=handle))
    written = []
    io._lib = types.SimpleNamespace(
        Sensor3D_WriteData=lambda h, cmd_buf: (written.append(cmd_buf.value), 0)[1]
    )
    return io, written


def test_io_write_data_requires_connection():
    io, _ = _io_with_capture(handle=None)
    with pytest.raises(NotConnectedException):
        io.write_data("AcquisitionStart")


def test_io_write_data_appends_value_with_equals():
    io, written = _io_with_capture()
    io.write_data("SetExposureTime", b"20000")
    assert written == [b"SetExposureTime=20000"]


def test_io_write_data_parameterless_has_no_equals():
    io, written = _io_with_capture()
    io.write_data("AcquisitionStart")
    assert written == [b"AcquisitionStart"]
