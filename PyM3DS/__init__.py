# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT

Public API for PyM3DS — a Python wrapper for wenglor M3DS sensor.

Sensor commands (Get*/Set*) are provided as fully typed methods on the M3DS
class via the generated mixin (PyM3DS/m3ds/_generated/commands.py), so IDEs offer
autocompletion. The command mixin is regenerated at build/install time by
tools/generate_commands.py.
"""
import logging

from ._common.flags import SensorCmdPrefix
from ._common.utils import get_version
from .m3ds._commands import (arg_types, arg_value_types, bytes_to_type,
                             sensor_commands, type_to_bytes)
from .m3ds._data_reader import Frame
from .m3ds._models import (ChunkInfo, ExtrinsicCameraParameters,
                           IntrinsicCameraParameters, SensorInfo)
from .m3ds._sdk import LowLevelException, SensorRetcode, SensorStatus, library_path
from .m3ds.enums import *
from .m3ds.exceptions import *
from .m3ds.m3ds import M3DS
from .m3ds.sdkutils import dll_version, get_device_info, update_device_list
from .m3ds.structures import ComponentInfo, DeviceInfo

__version__ = get_version()

# NullHandler: a library must not emit log output unless the app opts in.
_logger = logging.getLogger(__name__)
_logger.addHandler(logging.NullHandler())

# Record which core library was loaded (path + version). Guarded so the version is only
# read from the library when the application has actually enabled INFO logging.
if _logger.isEnabledFor(logging.INFO):
    _logger.info(f"Loaded M3DS core library: {library_path()} (version {dll_version()})")
