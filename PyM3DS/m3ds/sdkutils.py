# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""

from ctypes import byref, c_char, c_int

from ._models import SensorInfo
from ._sdk import LowLevelException, SensorRetcode, lib
from .structures import DeviceInfo
from .._common.utils import _decode

_VERSION_BUFFER_SIZE: int = 1024 * 1024  # 1 MB buffer for DLL version string


def dll_version():
    """
    dll_version() -> str

    Get the version of the DLL (SDK).

    Returns
    -------
    str
        The version of the core library (SDK).

    Raises
    ------
    LowLevelException
        If the SDK reports a non-OK return code.
    """
    _read_buf_size = _VERSION_BUFFER_SIZE
    _read_buf = (c_char * _read_buf_size)()

    response = lib.Sensor3D_GetVersion(_read_buf, _read_buf_size)

    retcode = SensorRetcode(response)

    if retcode != SensorRetcode.OK:
        raise LowLevelException(retcode)

    version = _read_buf.value.decode("utf-8")

    return version


def get_device_info(device_index: int) -> SensorInfo:
    """
    get_device_info(device_index) -> SensorInfo

    Get the information about a device discovered by update_device_list().

    Parameters
    ----------
    device_index : int
        Zero-based index of the device (call update_device_list() first).

    Returns
    -------
    SensorInfo
        The device's identity and network information.

    Raises
    ------
    LowLevelException
        If the SDK reports a non-OK return code.
    """
    device_info = DeviceInfo()
    response = lib.Sensor3D_GetDeviceInfo(device_index, byref(device_info))

    retcode = SensorRetcode(response)

    if retcode != SensorRetcode.OK:
        raise LowLevelException(retcode)

    return SensorInfo(
        serial_number=_decode(device_info.serial_number),
        article_number=_decode(device_info.article_number),
        mac=_decode(device_info.mac),
        ip=_decode(device_info.ip),
        netmask=_decode(device_info.netmask),
        gateway=_decode(device_info.gateway),
        device_type=_decode(device_info.device_type),
        device_state=_decode(device_info.device_state),
        firmware_version=_decode(device_info.firmware_version),
        hardware_version=_decode(device_info.hardware_version),
        user_defined_name=_decode(device_info.user_defined_name),
        connected_to=_decode(device_info.connected_to),
        authentication=device_info.authentication,
    )


def update_device_list() -> int:
    """
    update_device_list() -> int

    Update the device list.

    Returns
    -------
    int
        The number of devices found on the network.

    Raises
    ------
    LowLevelException
        If the SDK reports a non-OK return code.
    """
    device_count = c_int(0)

    response = lib.Sensor3D_UpdateDeviceList(byref(device_count))

    retcode = SensorRetcode(response)

    if retcode != SensorRetcode.OK:
        raise LowLevelException(retcode)

    return device_count.value
