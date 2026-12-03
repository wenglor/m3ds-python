# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT

Generic ASCII value codec shared by all M3DS-platform sensors.

Family-agnostic on purpose: it only knows the primitive types and the generic
Enum protocol. Sensor-family specifics (value masking, Union[int, float],
float precision, dataclass payloads) are layered on top in the family package
(see PyM3DS/m3ds/_commands.py).
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Callable


def bytes_to_type(ty: type, res: bytes, type_overrides: dict[Any, Callable[[bytes], Any]] | None = None) -> Any:
    """
    Decode the ASCII bytes returned by the sensor to the expected Python type.

    type_overrides maps a type to a callable(bytes) -> value for sensor-specific
    handling (e.g. a type whose sensor response is a string, not an integer).
    """
    if type_overrides and ty in type_overrides:
        return type_overrides[ty](res)
    if ty is int:
        return int(res.decode("ascii"))
    elif ty is float:
        return float(res.decode("ascii"))
    elif ty is str:
        return res.decode("ascii")
    elif ty is bool:
        return bool(int(res.decode("ascii")))
    elif ty is type(None):
        return None
    elif isinstance(ty, type) and issubclass(ty, Enum):
        return ty(int(res.decode("ascii")))
    raise TypeError(f"unexpected type {ty!r}")


def type_to_bytes(ty: type, arg: Any) -> bytes:
    """
    Encode a typed Python value to the ASCII bytes the sensor expects.
    """
    if ty is bool:
        return b"1" if arg else b"0"
    elif ty is int:
        return str(arg).encode("ascii")
    elif ty is float:
        from numpy import format_float_positional
        return format_float_positional(arg).encode("ascii")
    elif ty is str:
        return arg.encode("ascii")
    elif ty is type(None):
        return b""
    elif isinstance(ty, type) and issubclass(ty, Enum):
        return str(arg.value).encode("ascii")
    raise TypeError(f"unexpected type {ty!r}")
