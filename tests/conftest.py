"""
Shared fixtures and fakes for the offline PyM3DS unit tests.

Nothing here touches real hardware: the native library still loads at import (that needs no
sensor), but every call that would talk to a sensor is replaced by a fake at the connection,
I/O or ctypes-``lib`` seam.
"""
from __future__ import annotations

import pytest

from PyM3DS import SensorRetcode, SensorStatus
from PyM3DS.m3ds.structures import ComponentInfo


class FakeConnection:
    """
    Stand-in for M3DSConnection: a truthy/falsy ``handle`` plus a canned status.
    """

    def __init__(self, handle: object = True, status=SensorStatus.CONNECTED):
        self.handle = handle
        self._status = status
        self.close_calls = 0

    def read_status(self) -> SensorStatus:
        return self._status

    def close(self) -> int:
        self.close_calls += 1
        self.handle = None
        return SensorRetcode.OK.value

    def connect(self, timeout: int = 3000) -> None:
        self.handle = True

    def disconnect(self) -> None:
        self.close()


class RecordingIO:
    """
    Fake ISensorIO that records read/write calls and returns a canned read value.
    """

    def __init__(self, read_return: bytes = b""):
        self.read_calls: list[str] = []
        self.write_calls: list[tuple[str, bytes]] = []
        self.read_return = read_return

    def read_data(self, name: str) -> bytes:
        self.read_calls.append(name)
        return self.read_return

    def write_data(self, name: str, data: bytes = b"") -> SensorRetcode:
        self.write_calls.append((name, data))
        return SensorRetcode.OK


@pytest.fixture
def sensor():
    """
    A fresh, unconnected M3DS whose connection/IO can be swapped for fakes.
    """
    from PyM3DS import M3DS
    return M3DS("192.0.2.1")


@pytest.fixture
def make_component_info():
    """
    Build a ComponentInfo with just the fields the data-reader layout logic reads.
    """
    def _make(type_id: int, width: int = 0, height: int = 0,
              data_size_bytes: int = 0, bits_per_pixel: int = 16) -> ComponentInfo:
        info = ComponentInfo()
        info.type_id = type_id
        info.width = width
        info.height = height
        info.data_size_bytes = data_size_bytes
        info.bits_per_pixel = bits_per_pixel
        return info
    return _make
