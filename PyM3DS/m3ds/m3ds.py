# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import logging
from typing import Callable, ContextManager

from ._connection import M3DSConnection
from ._data_reader import Frame, M3DSDataReader
from ._generated.commands import M3DSCommands
from ._io import M3DSIO
from ._sdk import SensorRetcode, SensorStatus, check_retcode
from .exceptions import InvalidCommandTypeException, NotConnectedException
from .._common.sensor import BaseSensor
from .._common.utils import get_version


class M3DS(BaseSensor, M3DSCommands):
    """
    Class to represent wenglor M3DS Sensor.

    All ASCII Get*/Set* sensor commands are provided by the generated M3DSCommands
    mixin (PyM3DS/m3ds/_generated/commands.py), which delegates to the injected I/O
    layer. The M3DS class itself orchestrates the connection, I/O and data-reader layers.

    Attributes
    ----------
    ip : bytes
        a bytes-string containing the IP address of the sensor
    article_number : str
        order number (Article Number) of the sensor
    serial_number : str
        serial number of the sensor
    producer : str
        producer of the sensor
    firmware_version : str
        version of the firmware of the sensor
    hardware_id : str
        hardware ID of the sensor
    hardware_version : str
        hardware version of the sensor
    mac : str
        MAC address of the sensor
    camera_width : int
        full-resolution width of the sensor's camera in pixels
    camera_height : int
        full-resolution height of the sensor's camera in pixels
    """
    ip: bytes

    _logger: logging.Logger

    # Product Information
    article_number: str
    serial_number: str
    producer: str
    firmware_version: str
    hardware_id: str
    hardware_version: str
    mac: str

    # Sensor (full-resolution) geometry
    camera_width: int
    camera_height: int

    def __init__(self, ip: str, logger_name: str = __name__) -> None:
        """
        Constructor of the class 'M3DS'

        Parameters
        ----------
        ip : str
            IP Address of the sensor
        logger_name : str
            Name of the logger (default is the name of the module itself)
        """
        self.ip = ip.encode('utf-8')

        self._logger = logging.getLogger(logger_name)

        self._connection = M3DSConnection(self.ip)
        self._io = M3DSIO(self._connection)
        self._data = M3DSDataReader(self._connection)
        M3DSCommands.__init__(self, self._io)

        self.article_number = ""
        self.serial_number = ""
        self.producer = ""
        self.hardware_version = ""
        self.hardware_id = ""
        self.firmware_version = ""
        self.mac = ""

        self.camera_width = 0
        self.camera_height = 0

        self._logger.info(f'Sensor object with IP address {ip} has been instantiated | Package: PyM3DS | Version: {get_version()}')

    def __repr__(self) -> str:
        fields = ", ".join(f"{key}={value!r}" for key, value in self.info.items())
        return f"{type(self).__name__}({fields})"

    @property
    def info(self) -> dict:
        """
        info -> dict

        Cached sensor identity and local connection state as a dict (no SDK call).
        Product fields are the values cached at connect, so they are empty strings
        until connected.

        Returns
        -------
        dict
            Keys: ip, connected, article_number, serial_number, firmware_version,
            hardware_version, mac.
        """
        return {
            "ip": self.ip.decode("utf-8"),
            "connected": bool(self._connection.handle),
            "article_number": self.article_number,
            "serial_number": self.serial_number,
            "firmware_version": self.firmware_version,
            "hardware_version": self.hardware_version,
            "mac": self.mac,
        }

    def _cleanup_connection(self) -> int:
        retcode = self._connection.close()
        self._delete_product_info()
        return retcode

    def _delete_product_info(self) -> None:
        self._logger.debug(f'Sensor disconnected. Deleting product info ...')
        self.article_number = ""
        self.serial_number = ""
        self.producer = ""
        self.hardware_version = ""
        self.hardware_id = ""
        self.firmware_version = ""
        self.mac = ""
        self.camera_width = 0
        self.camera_height = 0

    def _get_product_info(self) -> None:
        self._logger.debug(f'Retrieving the product info from the Sensor ...')
        self.article_number = self.GetDeviceModelName()
        self.serial_number = self.GetDeviceSerialNumber()
        self.producer = self.GetDeviceVendorName()
        self.hardware_version = self.GetDeviceVersion()
        self.hardware_id = self.GetDeviceHwID()
        self.firmware_version = self.GetDeviceFirmwareVersion()
        self.mac = self.GetDeviceMACAddress().upper()
        self.camera_width = self.GetSensorWidth()
        self.camera_height = self.GetSensorHeight()

    def connect(self, timeout: int = 3000) -> None:
        """
        connect(timeout=3000) -> None

        Establishes the socket connection with the sensor by calling the Sensor3D_Connect() function,
        then caches the sensor identity. If reading the identity fails, the connection is closed again
        and the original exception is re-raised, so no half-open connection is left behind.

        Parameters
        ----------
        timeout : int, optional
            Time in milliseconds during which the connection is attempted (default is 3000).

        Raises
        ------
        AlreadyConnectedException
            If the sensor is already connected.
        SensorConnectException
            If the connection could not be established.
        LowLevelException
            If reading the sensor identity after connecting fails.
        """
        self._connection.connect(timeout)

        try:
            self._get_product_info()
        except BaseException:
            try:
                self._cleanup_connection()
            except Exception:
                self._logger.debug("Disconnect after a failed connect() also failed", exc_info=True)
            raise

        self._logger.info(f'Sensor successfully connected -> {self}')

    def disconnect(self) -> None:
        """
        disconnect() -> None

        Closes the socket connection with the sensor by calling the Sensor3D_Disconnect() function.
        Idempotent: calling it when the sensor is not connected is a no-op.

        Raises
        ------
        LowLevelException
            If the SDK reports a non-OK return code while disconnecting.
        """
        if not self._connection.handle:
            return

        article = self.article_number
        response = self._cleanup_connection()

        check_retcode(SensorRetcode(response))
        self._logger.debug(f"Sensor {article} disconnected successfully. Disconnection Status -> {SensorRetcode(response)}")

    def frame(self, timeout: int = 1000) -> ContextManager[Frame]:
        """
        frame(timeout=1000) -> ContextManager[Frame]

        Opens the next frame and yields a Frame whose accessors (by-type / by-index component reads,
        raw payload, size, id, chunks) all read that same frame; the frame is released on exit.

            with sensor.frame() as f:
                rng = f.get_component_by_type(ComponentType.RANGE)

        Parameters
        ----------
        timeout : int, optional
            Time in milliseconds to wait for the next frame (default is 1000).

        Returns
        -------
        ContextManager[Frame]
            A context manager yielding the Frame for the next acquired frame.

        Raises
        ------
        NotConnectedException
            If the sensor is not connected.
        LowLevelException
            If the SDK reports a non-OK return code while acquiring the frame.
        """
        return self._data.frame(timeout)

    def get_sensor_status(self) -> SensorStatus:
        """
        get_sensor_status() -> SensorStatus

        Returns the status of the sensor by calling Sensor3D_GetSensorStatus() function.
        Pure query: reading the status changes no connection state.

        Returns
        -------
        SensorStatus
            CONNECTED or DISCONNECTED.

        Raises
        ------
        LowLevelException
            If the SDK reports a non-OK return code while reading the status.
        """
        return self._connection.read_status()

    def is_connected(self) -> bool:
        """
        is_connected() -> bool

        Reports whether the sensor handle is alive and the sensor reports CONNECTED. Side-effect-free.

        Returns
        -------
        bool
            True while the sensor is connected, otherwise False.
        """
        return bool(self.get_sensor_status() & SensorStatus.CONNECTED) if self._connection.handle else False

    def register_frame_callback(self, callback: Callable[[Frame], None]) -> None:
        """
        register_frame_callback(callback) -> None

        Registers `callback`, invoked once per delivered frame with a Frame for that frame.

        Parameters
        ----------
        callback : Callable[[Frame], None]
            Called once per delivered frame with the Frame for that frame. The Frame is released
            after the callback returns, so it is valid only for the duration of the call and must
            not be retained.

        Raises
        ------
        NotConnectedException
            If the sensor is not connected.
        LowLevelException
            If the SDK reports a non-OK return code while registering the callback.
        """
        self._data.register_frame_callback(callback)

    def read_data(self, command: str) -> bytes:
        """
        read_data(command) -> bytes

        Reads a feature value from the sensor by calling the Sensor3D_ReadData() function.

        Parameters
        ----------
        command : str
            The ASCII Read Data command name, e.g. "GetExposureTime".

        Returns
        -------
        bytes
            The raw response bytes from the sensor.

        Raises
        ------
        NotConnectedException
            If the sensor is not connected.
        InvalidCommandTypeException
            If `command` is not a str.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        if not self._connection.handle:
            raise NotConnectedException

        if not isinstance(command, str):
            raise InvalidCommandTypeException(type(command))

        return self._io.read_data(command)

    def write_data(self, command: str) -> SensorRetcode:
        """
        write_data(command) -> SensorRetcode

        Writes a feature value to the sensor by calling the Sensor3D_WriteData() function.

        Parameters
        ----------
        command : str
            The full ASCII Write Data command, e.g. "SetExposureTime=20000".

        Returns
        -------
        SensorRetcode
            SensorRetcode.OK on success.

        Raises
        ------
        NotConnectedException
            If the sensor is not connected.
        InvalidCommandTypeException
            If `command` is not a str.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        if not self._connection.handle:
            raise NotConnectedException

        if not isinstance(command, str):
            raise InvalidCommandTypeException(type(command))

        return self._io.write_data(command)

    def unregister_frame_callback(self) -> None:
        """
        unregister_frame_callback() -> None

        Removes the registered frame callback; no further invocations occur after this returns.

        Raises
        ------
        NotConnectedException
            If the sensor is not connected.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        self._data.unregister_frame_callback()
