# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ISensorConnection(Protocol):
    """
    Socket lifecycle protocol — shared by all M3DS sensors.
    """

    def connect(self, timeout: int = 3000) -> None: ...

    def disconnect(self) -> None: ...

    def is_connected(self) -> bool: ...


@runtime_checkable
class ISensorIO(Protocol):
    """
    ASCII Get*/Set* command protocol — shared by all M3DS sensors.
    """

    def read_data(self, name: str) -> bytes: ...

    def write_data(self, name: str, data: bytes = b"") -> Any: ...
