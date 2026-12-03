# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from enum import Enum, IntEnum

from .api_registry import CONSTANTS


class AcquisitionEngine(Enum):
    """
    Enum for setting Acquisition Engine
    ACQUISITION_ENGINE_2D = 0
    ACQUISITION_ENGINE_3D = 1
    """
    ACQUISITION_ENGINE_2D = 0
    ACQUISITION_ENGINE_3D = 1


class AcquisitionMode(Enum):
    """
    Enum for setting Acquisition Mode
    CONTINUOUS = 0
    SINGLE_FRAME = 1
    """
    CONTINUOUS = 0
    SINGLE_FRAME = 1


class AcquisitionPriority(Enum):
    """
    Enum for setting Acquisition Priority
    ACCURATE = 1
    FAST = 2
    INDIVIDUAL = 0
    """
    ACCURATE = 1
    FAST = 2
    INDIVIDUAL = 0


class ChunkId(IntEnum):
    """
    Metadata chunk id reported by ChunkInfo.chunk_id and accepted by Frame.get_chunk_by_id.
    Values are the SDK's CHUNK_* constants from the API registry.
    """
    CRC32 = CONSTANTS["CHUNK_CRC32"]["default"]
    OVERTRIGGER = CONSTANTS["CHUNK_OVERTRIGGER"]["default"]
    TIMESTAMP = CONSTANTS["CHUNK_TIMESTAMP"]["default"]


class ComponentType(Enum):
    """
    Semantic component id reported by ComponentInfo.type_id.
    CONFIDENCE = 6
    INTENSITY = 1
    RANGE = 4

    Metadata is not a semantic component type: it is delivered by a separate
    chunk-carrier component (pixel format Data8, flagged by ComponentInfo.is_chunk)
    whose contents are read via the chunk API (see Frame.list_chunks / Frame.get_chunk_by_*).
    """
    CONFIDENCE = 6
    INTENSITY = 1
    RANGE = 4


class Decimation(Enum):
    """
    Enum for setting Decimation
    OFF = 1
    ON = 2
    """
    OFF = 1
    ON = 2


class LineMode(Enum):
    """
    Enum for setting the direction of a digital I/O line
    INPUT = 0
    OUTPUT = 1
    """
    INPUT = 0
    OUTPUT = 1


class LineSource(Enum):
    """
    Enum for setting the output signal of a digital I/O line
    FRAME_ACTIVE = 0
    SENSOR_BUSY = 1
    TIMER0 = 2
    """
    FRAME_ACTIVE = 0
    SENSOR_BUSY = 1
    TIMER0 = 2


class EncoderResetActivation(Enum):
    """
    Enum for setting Encoder Reset Activation
    ANY_EDGE = 0
    FALLING_EDGE = 2
    RISING_EDGE = 1
    """
    ANY_EDGE = 0
    FALLING_EDGE = 2
    RISING_EDGE = 1


class EncoderResetSource(Enum):
    """
    Enum for setting Encoder Reset Source
    LINE1 = 1
    LINE2 = 2
    LINE3 = 3
    LINE4 = 4
    SOFTWARE = 0
    """
    LINE1 = 1
    LINE2 = 2
    LINE3 = 3
    LINE4 = 4
    SOFTWARE = 0


class EncoderSource(Enum):
    """
    Enum for setting Encoder Source
    DISABLED = 0
    LINE1 = 1
    LINE2 = 2
    LINE3 = 3
    LINE4 = 4
    """
    DISABLED = 0
    LINE1 = 1
    LINE2 = 2
    LINE3 = 3
    LINE4 = 4


class Engine3D(Enum):
    """
    Enum for setting Engine3D
    PHASE = 1
    STRIPE = 0
    """
    PHASE = 1
    STRIPE = 0


class PixelFormatIntensity(Enum):
    """
    Enum for the Intensity component pixel format
    MONO12 = 0
    MONO8 = 1
    """
    MONO12 = 0
    MONO8 = 1


class PixelFormatRange(Enum):
    """
    Enum for the Range component pixel format
    COORD3D_ABC16 = 1
    COORD3D_ABC32F = 0
    """
    COORD3D_ABC16 = 1
    COORD3D_ABC32F = 0


class Projection2D(Enum):
    """
    Enum for setting the 2D projection pattern
    CROSSHAIR = 1
    SOLID = 0
    """
    CROSSHAIR = 1
    SOLID = 0
    # CHECKER = 2     # To be removed later. Added only for testing purpose
    # GRID = 3        # To be removed later. Added only for testing purpose


class SensorEnable(Enum):
    """
    Enum for setting SensorEnable functionality
    DISABLED = 0
    LINE1 = 1
    LINE2 = 2
    LINE3 = 3
    LINE4 = 4
    """
    DISABLED = 0
    LINE1 = 1
    LINE2 = 2
    LINE3 = 3
    LINE4 = 4


class SensorMode(Enum):
    """
    Enum for setting SensorMode functionality
    FRACTIONAL = 3
    FREERUN = 2
    PATTERN = 1
    POINTCLOUD = 4
    STATIC_ASYNC = 5
    STATIC_SYNC = 0
    """
    FRACTIONAL = 3
    FREERUN = 2
    PATTERN = 1
    POINTCLOUD = 4
    STATIC_ASYNC = 5
    STATIC_SYNC = 0


class SmoothingFilterKernel(Enum):
    """
    Enum for setting the smoothing filter kernel size
    THREE = 3
    FIVE = 5
    SEVEN = 7
    NINE = 9
    """
    THREE = 3
    FIVE = 5
    SEVEN = 7
    NINE = 9


class StackSize(Enum):
    """
    Enum for setting StackSize
    STACK_SIZE_14 = 14
    STACK_SIZE_23 = 23
    STACK_SIZE_26 = 26
    """
    STACK_SIZE_14 = 14
    STACK_SIZE_23 = 23
    STACK_SIZE_26 = 26


class TimerTriggerSource(Enum):
    """
    Enum for setting the event that starts the timer
    FRAME_END = 1
    FRAME_START = 0
    """
    FRAME_END = 1
    FRAME_START = 0


class TriggerSource(Enum):
    """
    Enum for setting Trigger Source
    INTERNAL = 0
    SOFTWARE = 1
    LINE1 = 2
    LINE2 = 3
    LINE3 = 4
    LINE4 = 5
    """
    INTERNAL = 0
    SOFTWARE = 1
    LINE1 = 2
    LINE2 = 3
    LINE3 = 4
    LINE4 = 5


class UserLED(Enum):
    """
    Enum for setting UserLED functionality
    GREEN = 1
    OFF = 0
    ORANGE = 3
    RED = 2
    """
    GREEN = 1
    OFF = 0
    ORANGE = 3
    RED = 2


class UserSet(Enum):
    """
    Enum for selecting a User Set
    DEFAULT = 0
    DARK = 1
    REFLECTIVE = 2
    TRANSLUCENT = 3
    ACCURATE = 4
    """
    DEFAULT = 0
    DARK = 1
    REFLECTIVE = 2
    TRANSLUCENT = 3
    ACCURATE = 4
