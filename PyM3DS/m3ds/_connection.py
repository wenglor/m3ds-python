# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import logging
from ctypes import POINTER, byref, c_char_p, c_int, c_int32

from ._sdk import SensorRetcode, SensorStatus, check_retcode, lib
from .exceptions import AlreadyConnectedException, SensorConnectException

__all__ = ["M3DSConnection"]


class M3DSConnection:
    """
    Owns the ctypes socket handle lifecycle for an M3DS sensor.
    """

    def __init__(self, ip: bytes) -> None:
        self.ip = ip
        self._lib = lib
        self._sensor_handle = POINTER(c_int)()
        self._status = c_int32(0)
        self._logger = logging.getLogger(__name__)

    def close(self) -> int:
        """
        Disconnect the DLL handle and reset it. Returns the raw DLL return code.
        """
        retcode = 0
        if self._sensor_handle:
            retcode = self._lib.Sensor3D_Disconnect(self._sensor_handle)
        self._sensor_handle = POINTER(c_int)()
        return retcode

    def connect(self, timeout: int = 3000) -> None:
        if self._sensor_handle:
            raise AlreadyConnectedException

        ip_c = c_char_p(self.ip)
        timeout_i = c_int32(timeout)
        self._sensor_handle = self._lib.Sensor3D_Connect(ip_c, timeout_i)

        if not self._sensor_handle:
            raise SensorConnectException

        status = self.read_status()

        if self._sensor_handle and status & SensorStatus.CONNECTED:
            self._logger.debug(f"Socket connection with the Sensor has been established successfully. Status: {status}")
        else:
            self.close()
            raise SensorConnectException

    def disconnect(self) -> None:
        self.close()

    @property
    def handle(self):
        return self._sensor_handle

    def is_connected(self) -> bool:
        return bool(self.read_status() & SensorStatus.CONNECTED) if self._sensor_handle else False

    def read_status(self) -> SensorStatus:
        """
        Read the sensor status from the DLL (no side effects).
        """
        response = self._lib.Sensor3D_GetSensorStatus(self._sensor_handle, byref(self._status))
        check_retcode(SensorRetcode(response))
        status = SensorStatus(int(self._status.value))
        self._logger.debug(f'Sensor found to be {status}')
        return status
