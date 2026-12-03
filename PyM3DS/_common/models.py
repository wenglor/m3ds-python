# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .flags import SensorCmdPrefix


@dataclass
class Command:
    """
    Describes a single sensor command: its wire name, value type and prefix flags.
    """
    name: str
    tys: Any
    flags: SensorCmdPrefix