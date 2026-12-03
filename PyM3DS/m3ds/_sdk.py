# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT

ctypes loader for the M3DS SDK shared library.

The superproject's deploy step builds one wheel per platform, vendoring that build's
binary at ``PyM3DS/m3ds/lib/vendor/<platform>/``, so an installed wheel is self-contained.
A source checkout ships no binary: point ``M3DS_LIBRARY_PATH`` at a ``Sensor3d.dll`` / ``libSensor3D.so``.
"""
from __future__ import annotations

import os
import platform
from ctypes import CDLL, cdll, c_char
from enum import Enum, IntFlag
from pathlib import Path

from packaging.version import InvalidVersion, Version

from .api_registry import FUNCTIONS, CONSTANTS
from .exceptions import *
from .._common.platform_target import detect_target_platform
from .._common.utils import get_version

# Platforms a core library is bundled for: vendor dir -> library file name.
_BINARY_NAMES = {
    "win_amd64": "Sensor3d.dll",
    "manylinux_x86_64": "libSensor3D.so",
}

# Environment variable holding the full path to a library file to load instead of the bundled one.
_LIBRARY_PATH_ENV = "M3DS_LIBRARY_PATH"

# Minimum M3DS core library version this PyM3DS release supports. An older core is missing
# functions PyM3DS needs, so load_lib() rejects it up front with a clear version error.
MIN_CORE_VERSION = Version("1.0.0")

# Buffer size (bytes) for reading the core version string via Sensor3D_GetVersion.
_VERSION_BUFFER_SIZE = 1024


def _lib_dir() -> Path:
    return Path(__file__).parent / "lib"


def _vendor_dll_path() -> Path | None:
    """
    Path of the core library bundled for the current platform, or None if none is shipped.
    """
    target_platform = detect_target_platform()
    binary_name = _BINARY_NAMES.get(target_platform)
    if binary_name is None:
        return None
    return _lib_dir() / "vendor" / target_platform / binary_name


def _resolve_library_path() -> Path:
    """
    Decide which M3DS core library file to load, and return its path.

    1. The library bundled in the installed package (``m3ds/lib/vendor/<platform>/``) is always
       preferred: it is the version PyM3DS ships with and is kept in sync with the wrapper.
    2. Only if no bundled library is present does the ``M3DS_LIBRARY_PATH`` environment variable
       apply, as a fallback giving the full path to a library file; a set-but-invalid value then
       raises rather than silently failing.

    Raises RuntimeError (unsupported platform) or FileNotFoundError (bundled library missing) when
    no valid override is set.
    """
    target_platform = detect_target_platform()
    bundled = _vendor_dll_path()
    if bundled is not None and bundled.is_file():
        return bundled

    override = os.environ.get(_LIBRARY_PATH_ENV)
    if override:
        override_path = Path(override)
        if not override_path.is_file():
            raise FileNotFoundError(
                f"{_LIBRARY_PATH_ENV} is set to '{override}', but no library file exists there. "
                f"Point it at the full path of the M3DS core library file."
            )
        return override_path

    supported = ", ".join(sorted(_BINARY_NAMES))
    if bundled is None:
        raise RuntimeError(
            f"PyM3DS has no M3DS core library for this platform ({target_platform}). A library is "
            f"bundled only for: {supported}. Use PyM3DS on a supported platform, or set "
            f"{_LIBRARY_PATH_ENV} to the full path of an M3DS core library file for this platform."
        )
    raise FileNotFoundError(
        "Could not find the M3DS core library. Tried:\n"
        f"  1. the library bundled with PyM3DS (not found at: {bundled}).\n"
        f"  2. the {_LIBRARY_PATH_ENV} environment variable (not set).\n"
        f"Reinstall PyM3DS with the bundled '{_BINARY_NAMES[target_platform]}' for this platform "
        f"(supported: {supported}), or set {_LIBRARY_PATH_ENV} to the full path of a library file."
    )


def _declare_function(lib: CDLL, func_name: str, argtypes: list[type], restype: type) -> None:
    """
    Declare a function from the shared library with error handling.
    """
    try:
        func = getattr(lib, func_name)
        func.argtypes = argtypes
        func.restype = restype
    except AttributeError as e:
        raise AttributeError(f"Function '{func_name}' not found in the library. Details: {e}")
    except Exception as e:
        raise RuntimeError(f"An error occurred while declaring function '{func_name}': {e}")


def _declare_constant(lib: CDLL, const_name: str, value) -> None:
    """
    Declare a constant from the shared library with error handling.
    """
    try:
        setattr(lib, const_name, value)
    except Exception as e:
        raise RuntimeError(f"An error occurred while declaring constant '{const_name}': {e}")


# Absolute path of the library that load_lib() actually loaded; exposed via library_path().
_library_path: Path | None = None


def _read_core_version(lib: CDLL) -> str:
    """
    Read the core library version string via Sensor3D_GetVersion.
    """
    buffer = (c_char * _VERSION_BUFFER_SIZE)()
    response = lib.Sensor3D_GetVersion(buffer, _VERSION_BUFFER_SIZE)
    if response != 0:  # WE_OK; SensorRetcode isn't defined yet while load_lib() runs
        raise RuntimeError(f"Could not read the M3DS core library version (error code {response}).")
    return buffer.value.decode("utf-8")


def _check_core_version(lib: CDLL, dll_path: Path) -> None:
    """
    Bind Sensor3D_GetVersion first and reject a core library older than MIN_CORE_VERSION.
    """
    _declare_function(
        lib,
        "Sensor3D_GetVersion",
        FUNCTIONS["Sensor3D_GetVersion"]["argtypes"],
        FUNCTIONS["Sensor3D_GetVersion"]["restype"],
    )
    version_str = _read_core_version(lib)
    try:
        found = Version(version_str)
    except InvalidVersion:
        return  # unrecognised format: don't block loading on a version we can't compare
    if found < MIN_CORE_VERSION:
        raise RuntimeError(
            f"PyM3DS {get_version()} requires M3DS core >= {MIN_CORE_VERSION}, "
            f"found {version_str} at {dll_path}."
        )


def load_lib() -> CDLL:
    """
    Resolve and load the M3DS shared library, then declare all functions and constants.
    """
    global _library_path
    dll_path = _resolve_library_path()

    try:
        # Ensure the loader can resolve any sibling dependencies of the library.
        if platform.system() == "Windows":
            os.add_dll_directory(str(dll_path.parent))
        lib = cdll.LoadLibrary(str(dll_path))
    except OSError as e:
        raise OSError(f'Error loading library ({dll_path.name}); Details: {e}')
    except Exception as e:
        raise RuntimeError(f"An error occurred: {e}")

    # Verify the core is new enough before binding the rest, so a too-old core reports a clear
    # version error instead of a cryptic "function not found" when a missing symbol is bound.
    _check_core_version(lib, dll_path)

    declare_attributes(lib)

    _library_path = dll_path
    return lib


def library_path() -> str:
    """
    Absolute path of the loaded M3DS core library (the bundled copy, or the M3DS_LIBRARY_PATH
    fallback when no library is bundled for this platform)."""
    return str(_library_path)


def declare_attributes(lib: CDLL) -> None:
    """
    Declare every function and constant from the API registry on the loaded library.
    """
    for func_name, func_info in FUNCTIONS.items():
        _declare_function(lib, func_name, func_info["argtypes"], func_info["restype"])

    for const_name, const_info in CONSTANTS.items():
        _declare_constant(lib, const_name, const_info["default"])


lib = load_lib()


class SensorStatus(IntFlag):
    """
    Status of the sensor. An IntFlag, so a raw status with additional bits set (e.g. the
    acquisition status the core ORs into this value) is accepted; test it with
    ``status & SensorStatus.CONNECTED``.
    """
    CONNECTED = lib.SENSOR_CONNECTED
    DISCONNECTED = lib.SENSOR_DISCONNECTED


class SensorRetcode(Enum):
    """
    Sensor return codes
    """
    # Success
    OK = lib.WE_OK

    # General Errors
    INVALID_HANDLE = lib.WE_ERR_INVALID_HANDLE
    NOT_CONNECTED = lib.WE_ERR_NOT_CONNECTED
    TIMEOUT = lib.WE_ERR_TIMEOUT
    UNHANDLED = lib.WE_ERR_UNHANDLED

    # Configuration Errors
    ARGUMENT_INVALID = lib.WE_ERR_ARGUMENT_INVALID
    ARGUMENT_NULLPTR = lib.WE_ERR_ARGUMENT_NULLPTR
    ARGUMENT_OUT_OF_RANGE = lib.WE_ERR_ARGUMENT_OUT_OF_RANGE
    DEVICE_BUSY = lib.WE_ERR_DEVICE_BUSY
    FEATURE_NOT_AVAILABLE = lib.WE_ERR_FEATURE_NOT_AVAILABLE
    FEATURE_NOT_FOUND = lib.WE_ERR_FEATURE_NOT_FOUND
    FEATURE_NOT_READABLE = lib.WE_ERR_FEATURE_NOT_READABLE
    FEATURE_NOT_WRITEABLE = lib.WE_ERR_FEATURE_NOT_WRITEABLE
    RETURN_BUFFER_TOO_SMALL = lib.WE_ERR_RETURN_BUFFER_TOO_SMALL

    # Communication Errors
    DATA_NOT_AVAILABLE = lib.WE_ERR_DATA_NOT_AVAILABLE
    NOT_AUTHORIZED = lib.WE_ERR_NOT_AUTHORIZED
    PROTOCOL_ERROR = lib.WE_ERR_PROTOCOL_ERROR
    SOCKET_COMMUNICATION = lib.WE_ERR_SOCKET_COMMUNICATION

    # Data processing Errors
    DATA_CORRUPTION = lib.WE_ERR_DATA_CORRUPTION
    DATA_STREAM_ERROR = lib.WE_ERR_DATA_STREAM_ERROR
    INSUFFICIENT_MEMORY = lib.WE_ERR_INSUFFICIENT_MEMORY
    PROCESSING_FAILED = lib.WE_ERR_PROCESSING_FAILED

    # File operation Errors
    FILE_ACCESS_DENIED = lib.WE_ERR_FILE_ACCESS_DENIED
    FILE_FORMAT_INVALID = lib.WE_ERR_FILE_FORMAT_INVALID
    FILE_NOT_FOUND = lib.WE_ERR_FILE_NOT_FOUND
    FILE_READ_ERROR = lib.WE_ERR_FILE_READ_ERROR
    FILE_WRITE_ERROR = lib.WE_ERR_FILE_WRITE_ERROR

    # Calibration Errors
    CALIBRATION_DATA_INVALID = lib.WE_ERR_CALIBRATION_DATA_INVALID
    CALIBRATION_FAILED = lib.WE_ERR_CALIBRATION_FAILED
    CALIBRATION_NOT_FOUND = lib.WE_ERR_CALIBRATION_NOT_FOUND


class LowLevelException(SensorException):
    """
    Represents a low-level exception that occurs when the sensor returns an error code.
    """

    def __init__(self, return_code: SensorRetcode) -> None:
        self.return_code = return_code
        self.message = f"Sensor responded with error code: {return_code} ({return_code.value})"
        super().__init__(self.message)


def check_retcode(retcode: SensorRetcode) -> None:
    """
    Raise LowLevelException unless the return code indicates success.
    """
    if retcode != SensorRetcode.OK:
        raise LowLevelException(retcode)
