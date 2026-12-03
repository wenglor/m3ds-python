# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from ctypes import (
    Structure, c_char, c_bool, c_uint8, c_uint16, c_uint32,
    c_uint64, c_int16, c_int32, c_int64, sizeof,
)

from .._common.utils import _decode

SENSOR3D_DEVICE_FIELD_LEN = 64
SENSOR3D_DEVICE_NAME_LEN = 128
SENSOR3D_FORMAT_NAME_LEN = 64


class ComponentInfo(Structure):
    """
    Ctypes Structure equivalent to the ComponentInfo struct in the M3DS SDK (defines.h).

    Describes one data component of a frame. All fields are outputs written by the SDK
    except ``struct_size``, which follows the same versioning convention as DeviceInfo:
    it must hold ``sizeof`` of the struct on the way in, so ``__init__`` fills it by hand
    (C++ does this automatically). Retrieve via Sensor3D_FrameGetComponentInfo[ByIndex].
    """
    _fields_ = [
        ("struct_size", c_uint32),  # IN: sizeof(ComponentInfo). OUT: bytes written
        ("index", c_uint32),  # component index, echoed back
        ("data_size_bytes", c_uint64),  # exact buffer size needed to read this component
        ("timestamp", c_uint64),  # acquisition timestamp in nanoseconds
        ("type_id", c_int64),  # 1=Intensity, 4=Range, 6=Confidence, 0x8001=Metadata
        ("format", c_int32),  # pixel format code, e.g. POINTCLOUD_ABC32F
        ("width", c_uint32),  # 2D: pixels per row. 1D: element count
        ("height", c_uint32),  # 2D: number of rows. 1D: 1
        ("bits_per_pixel", c_uint32),  # total bits per pixel across all channels
        ("region_offset_x", c_uint32),
        ("region_offset_y", c_uint32),
        ("part_count", c_uint32),  # > 1 for a planar (multi-part) component
        ("padding_x", c_uint16),  # trailing padding bytes per row
        ("padding_y", c_uint16),  # trailing padding rows
        ("group_id", c_int16),
        ("source_id", c_int16),
        ("region_id", c_int16),
        ("is_chunk", c_uint8),  # 1 = chunk/metadata component, not image data
        ("is_valid", c_uint8),  # 0 = decoder flagged this component malformed
        ("format_name", c_char * SENSOR3D_FORMAT_NAME_LEN),  # e.g. "Coord3D_ABC32f"
    ]

    def __init__(self) -> None:
        super().__init__()
        # struct_size must be filled by hand in Python (C++ does it on construction);
        # the SDK uses it to stay forward/backward compatible as the struct is extended.
        self.struct_size = sizeof(self)

    def __repr__(self) -> str:
        return (
            f"ComponentInfo("
            f"index={self.index}, "
            f"format={self.format:#010x}, "
            f"format_name={_decode(self.format_name)!r}, "
            f"width={self.width}, height={self.height}, "
            f"data_size_bytes={self.data_size_bytes})"
        )


class DeviceInfo(Structure):
    """
    Ctypes Structure equivalent to the DEVICE_INFO struct in the M3DS SDK.

    All fields are outputs written by the SDK except ``struct_size``, which must hold
    ``sizeof`` of the struct on the way in (C++ sets it automatically; ``__init__`` fills it
    by hand here) so the SDK stays forward/backward compatible as the struct is extended.
    ``get_device_info()`` converts this into the friendlier ``SensorInfo`` dataclass.
    """
    _fields_ = [
        ("struct_size", c_uint32),                                 # IN: sizeof(DeviceInfo)
        ("serial_number", c_char * SENSOR3D_DEVICE_FIELD_LEN),     # device serial number
        ("article_number", c_char * SENSOR3D_DEVICE_FIELD_LEN),    # order/article number (model)
        ("mac", c_char * SENSOR3D_DEVICE_FIELD_LEN),               # MAC address
        ("ip", c_char * SENSOR3D_DEVICE_FIELD_LEN),                # IPv4 address
        ("netmask", c_char * SENSOR3D_DEVICE_FIELD_LEN),           # subnet mask
        ("gateway", c_char * SENSOR3D_DEVICE_FIELD_LEN),           # default gateway
        ("device_type", c_char * SENSOR3D_DEVICE_FIELD_LEN),       # device type, e.g. "3D Sensor"
        ("device_state", c_char * SENSOR3D_DEVICE_FIELD_LEN),      # discovery state, e.g. "ACTIVE"
        ("firmware_version", c_char * SENSOR3D_DEVICE_FIELD_LEN),  # firmware version
        ("hardware_version", c_char * SENSOR3D_DEVICE_FIELD_LEN),  # hardware version
        ("user_defined_name", c_char * SENSOR3D_DEVICE_NAME_LEN),  # user-assigned device name
        ("connected_to", c_char * SENSOR3D_DEVICE_FIELD_LEN),      # host currently holding the device
        ("authentication", c_bool),                               # whether the device requires authentication
    ]

    def __init__(
            self,
            serial_number: str = "",
            article_number: str = "",
            mac: str = "",
            ip: str = "",
            netmask: str = "",
            gateway: str = "",
            device_type: str = "",
            device_state: str = "",
            firmware_version: str = "",
            hardware_version: str = "",
            user_defined_name: str = "",
            connected_to: str = "",
            authentication: bool = False,
    ) -> None:
        super().__init__()

        # struct_size must be filled by hand in Python (C++ does this automatically on
        # construction). The SDK uses it to remain forward/backward compatible as the
        # struct is extended, so it must reflect the size of the struct this build passes.
        self.struct_size = sizeof(self)

        self.serial_number = serial_number.encode("utf-8")
        self.article_number = article_number.encode("utf-8")
        self.mac = mac.encode("utf-8")
        self.ip = ip.encode("utf-8")
        self.netmask = netmask.encode("utf-8")
        self.gateway = gateway.encode("utf-8")
        self.device_type = device_type.encode("utf-8")
        self.device_state = device_state.encode("utf-8")
        self.firmware_version = firmware_version.encode("utf-8")
        self.hardware_version = hardware_version.encode("utf-8")
        self.user_defined_name = user_defined_name.encode("utf-8")
        self.connected_to = connected_to.encode("utf-8")
        self.authentication = authentication

    def __repr__(self) -> str:
        return (
            f"DeviceInfo("
            f"Article Number: {_decode(self.article_number)!r}, "
            f"Serial Number: {_decode(self.serial_number)!r}, "
            f"MAC: {_decode(self.mac)!r}, "
            f"IP: {_decode(self.ip)!r})"
        )
