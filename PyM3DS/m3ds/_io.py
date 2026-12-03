# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import logging
from ctypes import c_char, create_string_buffer

from ._sdk import SensorRetcode, check_retcode, lib
from .exceptions import NotConnectedException

__all__ = ["M3DSIO"]

_READ_BUFFER_SIZE: int = 128 * 1024  # read parameter buffer (bytes)


class M3DSIO:
    """
    ctypes ReadData/WriteData ASCII command I/O for the M3DS sensor.

    Issues the raw ReadData/WriteData calls and checks the return code.
    """

    def __init__(self, connection) -> None:
        self._connection = connection
        self._lib = lib
        self._read_buf_size = _READ_BUFFER_SIZE
        self._read_buf = (c_char * self._read_buf_size)()
        self._logger = logging.getLogger(__name__)

    def _send_ascii_command(self, command_bytes: bytes) -> SensorRetcode:
        if not self._connection.handle:
            raise NotConnectedException
        cmd_raw_buffer = create_string_buffer(command_bytes)
        response = self._lib.Sensor3D_WriteData(self._connection.handle, cmd_raw_buffer)

        check_retcode(SensorRetcode(response))

        self._logger.debug(f"Sensor WriteData {command_bytes}; Status -> {SensorRetcode(response)}")

        return SensorRetcode(response)

    def read_data(self, name: str) -> bytes:
        if not self._connection.handle:
            raise NotConnectedException
        cmd_ascii = name.encode("ascii")
        command_bytes = create_string_buffer(cmd_ascii)
        response = self._lib.Sensor3D_ReadData(self._connection.handle, command_bytes, self._read_buf, self._read_buf_size)
        check_retcode(SensorRetcode(response))

        output = self._read_buf.value

        self._logger.debug(f"Sensor ReadData {cmd_ascii} -> {output}")

        return output

    def write_data(self, name: str, data: bytes = b"") -> SensorRetcode:
        if not self._connection.handle:
            raise NotConnectedException

        command_bytes = name.encode("ascii")
        if len(data) != 0:
            command_bytes = command_bytes + b"=" + data

        return self._send_ascii_command(command_bytes)
