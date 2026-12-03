"""
Unit tests for the generic family-agnostic codec in _common/codec.py.

This base codec is shipped in the package but is not wired into the M3DS path (which uses
the layered codec in m3ds/_commands.py); these tests pin its standalone behaviour.
"""
from __future__ import annotations

import pytest

from PyM3DS import StackSize
from PyM3DS._common.codec import bytes_to_type, type_to_bytes


def test_primitive_roundtrips():
    assert type_to_bytes(int, 7) == b"7"
    assert bytes_to_type(int, b"7") == 7
    assert type_to_bytes(bool, True) == b"1"
    assert type_to_bytes(bool, False) == b"0"
    assert bytes_to_type(bool, b"0") is False
    assert type_to_bytes(str, "hi") == b"hi"
    assert bytes_to_type(str, b"hi") == "hi"
    assert type_to_bytes(type(None), None) == b""
    assert bytes_to_type(type(None), b"ignored") is None


def test_float_roundtrip():
    assert type_to_bytes(float, 1.5) == b"1.5"
    assert bytes_to_type(float, b"1.5") == 1.5


def test_enum_roundtrip():
    assert type_to_bytes(StackSize, StackSize.STACK_SIZE_23) == b"23"
    assert bytes_to_type(StackSize, b"23") == StackSize.STACK_SIZE_23


def test_type_override_is_applied():
    assert bytes_to_type(int, b"ab", {int: lambda raw: raw.decode().upper()}) == "AB"


def test_unexpected_type_raises():
    with pytest.raises(TypeError):
        bytes_to_type(list, b"x")
    with pytest.raises(TypeError):
        type_to_bytes(list, [])
