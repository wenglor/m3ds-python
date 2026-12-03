"""
Unit tests for the generated Get*/Set* command mixin against a fake I/O layer (no hardware).
"""
from __future__ import annotations

from PyM3DS import SensorRetcode, StackSize

from conftest import FakeConnection, RecordingIO


def _wired(sensor, read_return=b""):
    sensor._connection = FakeConnection(handle=True)
    io = RecordingIO(read_return=read_return)
    sensor._io = io
    return io


def test_int_getter_decodes_value(sensor):
    _wired(sensor, read_return=b"12345")
    assert sensor.GetExposureTime() == 12345


def test_enum_getter_decodes_value(sensor):
    io = _wired(sensor, read_return=b"23")
    assert sensor.GetStackSize() == StackSize.STACK_SIZE_23
    assert io.read_calls == ["GetStackSize"]


def test_int_setter_encodes_and_returns_retcode(sensor):
    io = _wired(sensor)
    assert sensor.SetExposureTime(5000) == SensorRetcode.OK
    assert io.write_calls == [("SetExposureTime", b"5000")]


def test_enum_setter_encodes_value(sensor):
    io = _wired(sensor)
    sensor.SetStackSize(StackSize.STACK_SIZE_23)
    assert io.write_calls == [("SetStackSize", b"23")]


def test_parameterless_command_sends_empty_data(sensor):
    io = _wired(sensor)
    sensor.SetAcquisitionStart()
    assert io.write_calls == [("SetAcquisitionStart", b"")]
