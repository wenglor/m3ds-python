# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from enum import Flag, auto


class SensorCmdPrefix(Flag):
    """
    Flag class to represent sensor command prefix
    """
    RawGet = auto()
    RawSet = auto()
    Get = auto()
    Set = auto()

    SetGet = Set | Get
    AllRaw = RawSet | RawGet
    All = AllRaw | SetGet