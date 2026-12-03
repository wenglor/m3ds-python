# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT

Source-of-truth command table for the M3DS sensor plus the M3DS-specific
ASCII value codec used by the generated command mixin (see _generated/commands.py).
"""
from __future__ import annotations

import enum
import json
import logging
from typing import Type, Union

from ._models import ExtrinsicCameraParameters, IntrinsicCameraParameters
from .enums import *
from .._common.flags import SensorCmdPrefix
from .._common.models import Command

logger = logging.getLogger(__name__)

_FLOAT_PRECISION: int = 4  # decimal places when serialising float values to ASCII
_UNION_FLOAT_PRECISION: int = 2  # decimal places when serialising Union[int, float] values to ASCII

arg_types = Union[
    Type[bool], Type[int], Type[float], Type[str], Type[None],
    Type[AcquisitionEngine], Type[AcquisitionMode], Type[AcquisitionPriority], Type[Decimation],
    Type[LineMode], Type[LineSource], Type[EncoderResetActivation],
    Type[EncoderResetSource], Type[EncoderSource], Type[Engine3D],
    Type[ExtrinsicCameraParameters], Type[IntrinsicCameraParameters],
    Type[PixelFormatIntensity], Type[PixelFormatRange], Type[Projection2D],
    Type[SensorEnable], Type[SensorMode], Type[SmoothingFilterKernel],
    Type[StackSize], Type[TimerTriggerSource], Type[TriggerSource],
    Type[UserLED], Type[UserSet],
]

arg_value_types = Union[
    bool, int, float, str, None,
    AcquisitionEngine, AcquisitionMode, AcquisitionPriority, Decimation,
    LineMode, LineSource, EncoderResetActivation,
    EncoderResetSource, EncoderSource, Engine3D,
    ExtrinsicCameraParameters, IntrinsicCameraParameters,
    PixelFormatIntensity, PixelFormatRange, Projection2D,
    SensorEnable, SensorMode, SmoothingFilterKernel,
    StackSize, TimerTriggerSource, TriggerSource,
    UserLED, UserSet,
]

# Bitmasks applied when deserialising enum values received from the sensor.
# Each mask limits the value to the bits actually used by that enum's range.
_ENUM_MASKS: dict[type, int] = {
    AcquisitionEngine: 0b1,
    AcquisitionMode: 0b1,
    AcquisitionPriority: 0b11,
    Decimation: 0b11,
    LineMode: 0b1,
    LineSource: 0b11,
    EncoderResetActivation: 0b11,
    EncoderResetSource: 0b111,
    EncoderSource: 0b111,
    Engine3D: 0b1,
    PixelFormatIntensity: 0b1,
    PixelFormatRange: 0b1,
    Projection2D: 0b1,
    SensorEnable: 0b111,
    SensorMode: 0b111,
    SmoothingFilterKernel: 0b1111,
    StackSize: 0b11111,
    TimerTriggerSource: 0b11,
    TriggerSource: 0b111,
    UserLED: 0b11,
    UserSet: 0b111,
}


def bytes_to_type(ty: arg_types, res: bytes) -> arg_value_types:
    try:
        if ty == bool:
            return bool(int(res))
        elif ty == int:
            return int(res)
        elif ty == float:
            return float(res.decode('ascii'))
        elif ty == str:
            return res.decode('utf-8')
        elif ty == type(None):
            return None
        elif ty == Union[int, float]:
            return round(float(res.decode('ascii')), _UNION_FLOAT_PRECISION)
        elif ty in _ENUM_MASKS:
            return ty(int(res.decode()) & _ENUM_MASKS[ty])
        elif ty is ExtrinsicCameraParameters or ty is IntrinsicCameraParameters:
            return ty(**json.loads(res.decode('utf-8')))
        else:
            raise TypeError(f"Unexpected type {str(ty)}")
    except ValueError as e:
        logger.error(
            f'The response from the sensor ({res.decode("utf-8")}) could not be converted to expected datatype ({ty}); Details: {e}')
        raise


def type_to_bytes(ty: arg_types, arg: arg_value_types) -> bytes:
    from numpy import format_float_positional
    if ty == bool and isinstance(arg, bool):
        return b"1" if arg else b"0"
    elif ty == int and isinstance(arg, int):
        return str(arg).encode("ascii")
    elif ty == float and isinstance(arg, float):
        return format_float_positional(round(arg, _FLOAT_PRECISION)).encode("ascii")
    elif ty == str and isinstance(arg, str):
        return arg.encode("ascii")
    elif ty == type(None) and arg is None:
        return b""
    elif ty == Union[int, float] and isinstance(arg, (int, float)):
        return format_float_positional(round(arg, _UNION_FLOAT_PRECISION)).encode("ascii")
    elif isinstance(ty, type) and issubclass(ty, enum.Enum):
        return str(arg.value).encode("ascii")
    elif not isinstance(arg, ty):
        raise ValueError(f'Unexpected value; expecting {ty.__name__}, got {type(arg).__name__}')
    else:
        raise TypeError(f"Unexpected type {str(ty)}")


sensor_commands = [
    Command('AcquisitionEngine', AcquisitionEngine, SensorCmdPrefix.SetGet),
    Command('AcquisitionEngineMax', AcquisitionEngine, SensorCmdPrefix.Get),
    Command('AcquisitionEngineMin', AcquisitionEngine, SensorCmdPrefix.Get),
    Command('AcquisitionFrameRate', Union[int, float], SensorCmdPrefix.SetGet),
    Command('AcquisitionFrameRateMax', float, SensorCmdPrefix.Get),
    Command('AcquisitionFrameRateMin', float, SensorCmdPrefix.Get),
    Command('AcquisitionMode', AcquisitionMode, SensorCmdPrefix.SetGet),
    Command('AcquisitionModeMax', AcquisitionMode, SensorCmdPrefix.Get),
    Command('AcquisitionModeMin', AcquisitionMode, SensorCmdPrefix.Get),
    Command('AcquisitionPriority', AcquisitionPriority, SensorCmdPrefix.SetGet),
    Command('AcquisitionStart', type(None), SensorCmdPrefix.Set),
    Command('AcquisitionStop', type(None), SensorCmdPrefix.Set),
    Command('AutoAdjust', type(None), SensorCmdPrefix.SetGet),
    Command('AutoAdjustAOIHeight', int, SensorCmdPrefix.SetGet),
    Command('AutoAdjustAOIHeightMax', int, SensorCmdPrefix.Get),
    Command('AutoAdjustAOIHeightMin', int, SensorCmdPrefix.Get),
    Command('AutoAdjustAOIOffsetX', int, SensorCmdPrefix.SetGet),
    Command('AutoAdjustAOIOffsetXMax', int, SensorCmdPrefix.Get),
    Command('AutoAdjustAOIOffsetXMin', int, SensorCmdPrefix.Get),
    Command('AutoAdjustAOIOffsetY', int, SensorCmdPrefix.SetGet),
    Command('AutoAdjustAOIOffsetYMax', int, SensorCmdPrefix.Get),
    Command('AutoAdjustAOIOffsetYMin', int, SensorCmdPrefix.Get),
    Command('AutoAdjustAOIWidth', int, SensorCmdPrefix.SetGet),
    Command('AutoAdjustAOIWidthMax', int, SensorCmdPrefix.Get),
    Command('AutoAdjustAOIWidthMin', int, SensorCmdPrefix.Get),
    Command('ChunkEnableTimestamp', bool, SensorCmdPrefix.SetGet),
    Command('ChunkEnableTimestampMax', bool, SensorCmdPrefix.Get),
    Command('ChunkEnableTimestampMin', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableConfidence', bool, SensorCmdPrefix.SetGet),
    Command('ComponentEnableConfidenceMax', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableConfidenceMin', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableFractional', bool, SensorCmdPrefix.SetGet),
    Command('ComponentEnableFractionalMax', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableFractionalMin', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableHDR', bool, SensorCmdPrefix.SetGet),
    Command('ComponentEnableHDRMax', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableHDRMin', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableIntensity', bool, SensorCmdPrefix.SetGet),
    Command('ComponentEnableIntensityMax', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableIntensityMin', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableRange', bool, SensorCmdPrefix.SetGet),
    Command('ComponentEnableRangeMax', bool, SensorCmdPrefix.Get),
    Command('ComponentEnableRangeMin', bool, SensorCmdPrefix.Get),
    Command('ConfidenceFilter', bool, SensorCmdPrefix.SetGet),
    Command('ConfidenceThreshold', int, SensorCmdPrefix.SetGet),
    Command('ConfidenceThresholdMax', int, SensorCmdPrefix.Get),
    Command('ConfidenceThresholdMin', int, SensorCmdPrefix.Get),
    Command('Decimation', Decimation, SensorCmdPrefix.SetGet),
    Command('DecimationMax', Decimation, SensorCmdPrefix.Get),
    Command('DecimationMin', Decimation, SensorCmdPrefix.Get),
    Command('DeviceFirmwareVersion', str, SensorCmdPrefix.Get),
    Command('DeviceHwID', str, SensorCmdPrefix.Get),
    Command('DeviceMACAddress', str, SensorCmdPrefix.Get),
    Command('DeviceModelName', str, SensorCmdPrefix.Get),
    Command('DeviceReset', type(None), SensorCmdPrefix.Set),
    Command('DeviceSerialNumber', str, SensorCmdPrefix.Get),
    Command('DeviceVendorName', str, SensorCmdPrefix.Get),
    Command('DeviceVersion', str, SensorCmdPrefix.Get),
    Command('EA1LineMode', LineMode, SensorCmdPrefix.SetGet),
    Command('EA1LineModeMax', LineMode, SensorCmdPrefix.Get),
    Command('EA1LineModeMin', LineMode, SensorCmdPrefix.Get),
    Command('EA1LineSource', LineSource, SensorCmdPrefix.SetGet),
    Command('EA1LineSourceMax', LineSource, SensorCmdPrefix.Get),
    Command('EA1LineSourceMin', LineSource, SensorCmdPrefix.Get),
    Command('EA2LineMode', LineMode, SensorCmdPrefix.SetGet),
    Command('EA2LineModeMax', LineMode, SensorCmdPrefix.Get),
    Command('EA2LineModeMin', LineMode, SensorCmdPrefix.Get),
    Command('EA2LineSource', LineSource, SensorCmdPrefix.SetGet),
    Command('EA2LineSourceMax', LineSource, SensorCmdPrefix.Get),
    Command('EA2LineSourceMin', LineSource, SensorCmdPrefix.Get),
    Command('EA3LineMode', LineMode, SensorCmdPrefix.SetGet),
    Command('EA3LineModeMax', LineMode, SensorCmdPrefix.Get),
    Command('EA3LineModeMin', LineMode, SensorCmdPrefix.Get),
    Command('EA3LineSource', LineSource, SensorCmdPrefix.SetGet),
    Command('EA3LineSourceMax', LineSource, SensorCmdPrefix.Get),
    Command('EA3LineSourceMin', LineSource, SensorCmdPrefix.Get),
    Command('EA4LineMode', LineMode, SensorCmdPrefix.SetGet),
    Command('EA4LineModeMax', LineMode, SensorCmdPrefix.Get),
    Command('EA4LineModeMin', LineMode, SensorCmdPrefix.Get),
    Command('EA4LineSource', LineSource, SensorCmdPrefix.SetGet),
    Command('EA4LineSourceMax', LineSource, SensorCmdPrefix.Get),
    Command('EA4LineSourceMin', LineSource, SensorCmdPrefix.Get),
    Command('Engine3D', Engine3D, SensorCmdPrefix.SetGet),
    Command('Engine3DMax', Engine3D, SensorCmdPrefix.Get),
    Command('Engine3DMin', Engine3D, SensorCmdPrefix.Get),
    Command('ExposureTime', int, SensorCmdPrefix.SetGet),
    Command('ExposureTimeMax', int, SensorCmdPrefix.Get),
    Command('ExposureTimeMin', int, SensorCmdPrefix.Get),
    Command('ExtendedWorkingArea', bool, SensorCmdPrefix.SetGet),
    Command('ExtendedWorkingAreaMax', bool, SensorCmdPrefix.Get),
    Command('ExtendedWorkingAreaMin', bool, SensorCmdPrefix.Get),
    Command('ExtrinsicCameraParameters', ExtrinsicCameraParameters, SensorCmdPrefix.Get),
    Command('Gain', int, SensorCmdPrefix.SetGet),
    Command('GainMax', int, SensorCmdPrefix.Get),
    Command('GainMin', int, SensorCmdPrefix.Get),
    Command('HDRMode', bool, SensorCmdPrefix.SetGet),
    Command('HDRModeMax', bool, SensorCmdPrefix.Get),
    Command('HDRModeMin', bool, SensorCmdPrefix.Get),
    Command('Height', int, SensorCmdPrefix.Get),
    Command('InputQueueCounter', int, SensorCmdPrefix.Get),
    Command('InputQueueSize', int, SensorCmdPrefix.SetGet),
    Command('IntrinsicCameraParameters', IntrinsicCameraParameters, SensorCmdPrefix.Get),
    Command('LEDActivate', bool, SensorCmdPrefix.SetGet),
    Command('LightBrightness', int, SensorCmdPrefix.SetGet),
    Command('LightBrightnessMax', int, SensorCmdPrefix.Get),
    Command('LightBrightnessMin', int, SensorCmdPrefix.Get),
    Command('LostFramesDevice', int, SensorCmdPrefix.Get),
    Command('LostFramesSDK', int, SensorCmdPrefix.Get),
    Command('LostFramesTotal', int, SensorCmdPrefix.Get),
    Command('MedianFilter', bool, SensorCmdPrefix.SetGet),
    Command('MedianFilterMax', bool, SensorCmdPrefix.Get),
    Command('MedianFilterMin', bool, SensorCmdPrefix.Get),
    Command('OutlierFilter', bool, SensorCmdPrefix.SetGet),
    Command('OutlierFilterMax', bool, SensorCmdPrefix.Get),
    Command('OutlierFilterMin', bool, SensorCmdPrefix.Get),
    Command('OutlierFilterMinCluster', int, SensorCmdPrefix.SetGet),
    Command('OutlierFilterMinClusterMax', int, SensorCmdPrefix.Get),
    Command('OutlierFilterMinClusterMin', int, SensorCmdPrefix.Get),
    Command('OutlierFilterSigma', float, SensorCmdPrefix.SetGet),
    Command('OutlierFilterSigmaMax', float, SensorCmdPrefix.Get),
    Command('OutlierFilterSigmaMin', float, SensorCmdPrefix.Get),
    Command('OutputQueueCounter', int, SensorCmdPrefix.Get),
    Command('OutputQueueSize', int, SensorCmdPrefix.SetGet),
    Command('PayloadSize', int, SensorCmdPrefix.Get),
    Command('PixelFormatIntensity', PixelFormatIntensity, SensorCmdPrefix.SetGet),
    Command('PixelFormatRange', PixelFormatRange, SensorCmdPrefix.SetGet),
    Command('Projection2D', Projection2D, SensorCmdPrefix.SetGet),
    Command('Projection2DMax', Projection2D, SensorCmdPrefix.Get),
    Command('Projection2DMin', Projection2D, SensorCmdPrefix.Get),
    Command('ResetOutputQueue', type(None), SensorCmdPrefix.Set),
    Command('ResetStreamStatistics', type(None), SensorCmdPrefix.Set),
    Command('Scan3dAxisMaxA', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMaxB', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMaxC', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMaxStartA', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMaxStartB', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMinA', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMinB', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMinC', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMinStartA', float, SensorCmdPrefix.Get),
    Command('Scan3dAxisMinStartB', float, SensorCmdPrefix.Get),
    Command('SensorEnable', SensorEnable, SensorCmdPrefix.SetGet),
    Command('SensorHeight', int, SensorCmdPrefix.Get),
    Command('SensorWidth', int, SensorCmdPrefix.Get),
    Command('SmoothingFilter', bool, SensorCmdPrefix.SetGet),
    Command('SmoothingFilterKernel', SmoothingFilterKernel, SensorCmdPrefix.SetGet),
    Command('SmoothingFilterKernelMax', SmoothingFilterKernel, SensorCmdPrefix.Get),
    Command('SmoothingFilterKernelMin', SmoothingFilterKernel, SensorCmdPrefix.Get),
    Command('SmoothingFilterMax', bool, SensorCmdPrefix.Get),
    Command('SmoothingFilterMin', bool, SensorCmdPrefix.Get),
    Command('SoftwareTrigger', type(None), SensorCmdPrefix.Set),
    Command('StackSize', StackSize, SensorCmdPrefix.SetGet),
    Command('StackSizeMax', StackSize, SensorCmdPrefix.Get),
    Command('StackSizeMin', StackSize, SensorCmdPrefix.Get),
    Command('StreamProcessFrequency', float, SensorCmdPrefix.Get),
    Command('StreamReceiveBitrate', float, SensorCmdPrefix.Get),
    Command('StreamReceiveFrequency', float, SensorCmdPrefix.Get),
    Command('TemperatureCPU', float, SensorCmdPrefix.Get),
    Command('TemperatureImageSensor', float, SensorCmdPrefix.Get),
    Command('TemperatureInternalHousing', float, SensorCmdPrefix.Get),
    Command('TemperatureLED', float, SensorCmdPrefix.Get),
    Command('TemperatureLightEngine', float, SensorCmdPrefix.Get),
    Command('Timer0Delay', int, SensorCmdPrefix.SetGet),
    Command('Timer0DelayMax', int, SensorCmdPrefix.Get),
    Command('Timer0DelayMin', int, SensorCmdPrefix.Get),
    Command('Timer0Duration', int, SensorCmdPrefix.SetGet),
    Command('Timer0DurationMax', int, SensorCmdPrefix.Get),
    Command('Timer0DurationMin', int, SensorCmdPrefix.Get),
    Command('Timer0Source', TimerTriggerSource, SensorCmdPrefix.SetGet),
    Command('Timer0SourceMax', TimerTriggerSource, SensorCmdPrefix.Get),
    Command('Timer0SourceMin', TimerTriggerSource, SensorCmdPrefix.Get),
    Command('TriggerSource', TriggerSource, SensorCmdPrefix.SetGet),
    Command('TriggerSourceMax', TriggerSource, SensorCmdPrefix.Get),
    Command('TriggerSourceMin', TriggerSource, SensorCmdPrefix.Get),
    Command('UserLED', UserLED, SensorCmdPrefix.SetGet),
    Command('UserLEDMax', UserLED, SensorCmdPrefix.Get),
    Command('UserLEDMin', UserLED, SensorCmdPrefix.Get),
    Command('UserSetCurrent', UserSet, SensorCmdPrefix.Get),
    Command('UserSetDefault', UserSet, SensorCmdPrefix.SetGet),
    Command('UserSetDefaultMax', UserSet, SensorCmdPrefix.Get),
    Command('UserSetDefaultMin', UserSet, SensorCmdPrefix.Get),
    Command('UserSetLoad', UserSet, SensorCmdPrefix.Set),
    Command('UserSetSave', UserSet, SensorCmdPrefix.Set),
    Command('Width', int, SensorCmdPrefix.Get),
    Command('WorkingAreaCFilter', bool, SensorCmdPrefix.SetGet),
    Command('WorkingAreaCMax', int, SensorCmdPrefix.SetGet),
    Command('WorkingAreaCMin', int, SensorCmdPrefix.SetGet),
]
