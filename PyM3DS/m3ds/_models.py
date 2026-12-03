# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ChunkInfo:
    """
    Dataclass describing one metadata chunk of a frame, from Sensor3D_FrameGetChunkInfo*.
    """
    index: int  # position within the frame's chunk list
    chunk_id: int  # semantic chunk id, compares equal to ChunkId
    size_bytes: int  # exact buffer size needed to read this chunk


@dataclass
class ExtrinsicCameraParameters:
    """
    Dataclass representing the 4x4 homogeneous extrinsic camera matrix.
    Fields follow row-major notation: mRC where R=row, C=column (0-indexed).
    """
    m00: float
    m01: float
    m02: float
    m03: float
    m10: float
    m11: float
    m12: float
    m13: float
    m20: float
    m21: float
    m22: float
    m23: float
    m30: float
    m31: float
    m32: float
    m33: float


@dataclass
class IntrinsicCameraParameters:
    """
    Dataclass representing intrinsic camera parameters: focal lengths, optical center,
    radial distortion (k1, k2, k3), tangential distortion (p1, p2), and skew (alpha).
    """
    alpha: float              # skew coefficient
    focal_length_x: float     # focal length, x (pixels)
    focal_length_y: float     # focal length, y (pixels)
    k1: float                 # radial distortion coefficient 1
    k2: float                 # radial distortion coefficient 2
    k3: float                 # radial distortion coefficient 3
    optical_center_x: float   # principal point, x (pixels)
    optical_center_y: float   # principal point, y (pixels)
    p1: float                 # tangential distortion coefficient 1
    p2: float                 # tangential distortion coefficient 2


@dataclass
class SensorInfo:
    """
    Dataclass to represent sensor info; contains the information of a single sensor retrieved from Sensor3D_GetDeviceInfo() function
    """
    serial_number: str       # device serial number
    article_number: str      # order/article number (model)
    mac: str                 # MAC address
    ip: str                  # IPv4 address
    netmask: str             # subnet mask
    gateway: str             # default gateway
    device_type: str         # device type, e.g. "3D Sensor"
    device_state: str        # discovery state, e.g. "ACTIVE"
    firmware_version: str    # firmware version
    hardware_version: str    # hardware version
    user_defined_name: str   # user-assigned device name
    connected_to: str        # host currently holding the device, if any
    authentication: bool     # whether the device requires authentication
