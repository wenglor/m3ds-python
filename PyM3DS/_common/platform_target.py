# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT

Detection of the platform the running Python interpreter targets, used to pick the bundled
M3DS core library (lib/vendor/<target>/).
"""
from __future__ import annotations

import platform
import struct

_ARCH_ALIASES = {
    "amd64": "x86_64",
    "x86_64": "x86_64",
    "x64": "x86_64",
    "i386": "x86",
    "i686": "x86",
    "x86": "x86",
    "aarch64": "arm64",
    "arm64": "arm64",
}


def _interpreter_arch() -> str:
    machine = platform.machine().lower()
    arch = _ARCH_ALIASES.get(machine, machine or "unknown")
    # platform.machine() reports the OS architecture; a 32-bit interpreter on a 64-bit OS can
    # only load 32-bit libraries, so the pointer size decides.
    if struct.calcsize("P") != 8:
        arch = {"x86_64": "x86", "arm64": "arm"}.get(arch, arch)
    return arch


def detect_target_platform() -> str:
    """
    Return the target name for the running interpreter.

    The supported targets match their lib/vendor/<target>/ directory: ``win_amd64`` (64-bit Python
    on x86-64 Windows) and ``manylinux_x86_64`` (64-bit Python on x86-64 Linux). Every other
    combination gets a descriptive name such as ``win32``, ``win_arm64``, ``linux_aarch64`` or
    ``macos_arm64``. Never raises; deciding whether a target is supported is up to the caller.
    """
    system = platform.system()
    arch = _interpreter_arch()

    if system == "Windows":
        return {"x86_64": "win_amd64", "x86": "win32"}.get(arch, f"win_{arch}")
    if system == "Linux":
        if arch == "x86_64":
            return "manylinux_x86_64"
        return f"linux_{'aarch64' if arch == 'arm64' else 'i686' if arch == 'x86' else arch}"
    if system == "Darwin":
        return f"macos_{arch}"
    return f"{(system or 'unknown').lower()}_{arch}"
