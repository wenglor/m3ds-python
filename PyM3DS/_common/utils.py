# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from importlib.metadata import PackageNotFoundError, version


def _decode(value: bytes) -> str:
    return value.decode("utf-8", errors="ignore").rstrip("\0")


def get_version() -> str:
    """
    get_version() -> str

    Return the installed PyM3DS package version (e.g. "1.0.0"), distinct from the
    underlying SDK/DLL version reported by dll_version().

    Returns
    -------
    str
        The installed PyM3DS version, or "Unknown" if the distribution metadata cannot
        be found (e.g. when running from an uninstalled source tree).
    """
    pkg = __package__.split('.')[0] if __package__ else __name__.split('.')[0]
    try:
        return version(pkg)
    except PackageNotFoundError:
        return "Unknown"
