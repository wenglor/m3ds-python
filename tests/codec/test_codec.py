"""
Unit tests for the ASCII value codec (bytes_to_type / type_to_bytes).
"""
from __future__ import annotations

from typing import Union

import pytest

from PyM3DS import bytes_to_type, type_to_bytes
from PyM3DS import Decimation, StackSize


def test_int_roundtrip():
    assert type_to_bytes(int, 42) == b"42"
    assert bytes_to_type(int, b"42") == 42


def test_bool_roundtrip():
    assert type_to_bytes(bool, True) == b"1"
    assert type_to_bytes(bool, False) == b"0"
    assert bytes_to_type(bool, b"1") is True
    assert bytes_to_type(bool, b"0") is False


def test_float_roundtrip():
    assert type_to_bytes(float, 3.14159) == b"3.1416"  # rounded to 4 dp
    assert bytes_to_type(float, b"3.14") == 3.14


def test_str_roundtrip():
    assert type_to_bytes(str, "M3DS217") == b"M3DS217"
    assert bytes_to_type(str, b"M3DS217") == "M3DS217"


def test_none_roundtrip():
    assert type_to_bytes(type(None), None) == b""
    assert bytes_to_type(type(None), b"ignored") is None


def test_union_int_float_rounds_to_two_dp():
    assert type_to_bytes(Union[int, float], 2.345) == b"2.35"
    assert bytes_to_type(Union[int, float], b"2.345") == 2.35


def test_enum_roundtrip():
    assert type_to_bytes(StackSize, StackSize.STACK_SIZE_23) == b"23"
    assert bytes_to_type(StackSize, b"23") == StackSize.STACK_SIZE_23


def test_enum_decode_is_masked():
    # Decimation uses a 2-bit mask; high bits are stripped before lookup.
    assert bytes_to_type(Decimation, b"2") == Decimation.ON


def test_type_to_bytes_rejects_wrong_value_type():
    with pytest.raises(ValueError):
        type_to_bytes(int, "not-an-int")


def test_bytes_to_type_rejects_non_numeric():
    with pytest.raises(ValueError):
        bytes_to_type(int, b"not-a-number")
