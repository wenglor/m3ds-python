# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations


class SensorException(Exception):
    """
    Class for sensor exceptions
    """
    pass


class AcquisitionNotStartedException(SensorException):
    """
    Exception for Acquisition Not Started. Thrown if attempted to read pointcloud, while acquisition is not started.
    """

    def __init__(self: AcquisitionNotStartedException, sensor_status: str) -> None:
        super().__init__(f'Acquisition was not started; sensor status actual: {sensor_status})')


class AlreadyConnectedException(SensorException):
    """
    Exception for Already Connected. Thrown if attempted to connect with the sensor, while it is already connected.
    """

    def __init__(self: AlreadyConnectedException) -> None:
        super().__init__(f'Sensor is already connected.')


class ComponentNotFoundException(SensorException):
    """
    Exception for a missing frame component. Thrown when a frame does not contain a
    component of the expected type (e.g. Range/Intensity/Confidence) during extraction.
    """

    def __init__(self: ComponentNotFoundException, component: str) -> None:
        super().__init__(f'Frame does not contain the expected {component} component.')


class FrameReleasedException(SensorException):
    """
    Exception for use-after-release of a Frame. Thrown when a Frame accessor is called after its
    frame has been released (context exited, release() called, or the delivering callback returned).
    """

    def __init__(self: FrameReleasedException) -> None:
        super().__init__('Frame has been released; its data is no longer accessible.')


class InvalidCommandTypeException(SensorException):
    """
    Exception for Invalid Command. Thrown if the argument provided to the read_data() or write_data() method is invalid.
    """

    def __init__(self: InvalidCommandTypeException, command_data_type: type) -> None:
        self.message = f'Invalid command. Commands in Datatype "{command_data_type.__name__}" are not supported. Please refer M3DS Documentation.'
        super().__init__(self.message)


class LoggingStarted(Exception):
    """
    Exception to raise when an operation is not allowed while the logging has been started.
    """

    def __init__(self: LoggingStarted, message: str) -> None:
        super().__init__(message)


class NoDevicesFoundException(SensorException):
    """
    Exception for No Devices Found. Thrown if there are no devices found, when list_devices() function gets called.
    """

    def __init__(self: NoDevicesFoundException, ip: str) -> None:
        super().__init__(f'No M3DS Device was found at IP Address: {ip}')


class NotConnectedException(SensorException):
    """
    Exception for Not Connected. Thrown if attempted to call any method on the 'sensor' object, while it is not connected.
    """

    def __init__(self: NotConnectedException) -> None:
        super().__init__(f'Sensor is not connected.')


class SensorConnectException(SensorException):
    """
    Sensor Connect Exception. Thrown in case the connection attempt with the sensor was unsuccessful.
    """

    def __init__(self: SensorConnectException) -> None:
        super().__init__(f'Sensor could not be connected.')
