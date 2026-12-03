# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .interfaces import ISensorConnection


class BaseSensor(ABC):
    """
    Abstract base class for all M3DS-platform sensors.

    Subclasses must set self._connection, self._io and self._data in __init__.
    """

    _connection: "ISensorConnection"

    def __enter__(self) -> "BaseSensor":
        self.connect()
        return self

    def __exit__(self, _type, _value, _traceback) -> None:
        self.disconnect()

    @abstractmethod
    def connect(self, timeout: int = 3000) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...