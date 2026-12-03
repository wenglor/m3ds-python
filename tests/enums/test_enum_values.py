"""
Lock the integer values of the public enums after the GenICam rename (#168836).

Names changed in 1.0; values MUST NOT — anything keyed on ``.value`` or the wire format
depends on these staying fixed.
"""
from __future__ import annotations

import PyM3DS
from PyM3DS import (
    AcquisitionEngine, AcquisitionMode, ChunkId, ChunkInfo, ComponentType, Decimation, EncoderResetSource,
    EncoderSource, Engine3D, SensorEnable,
    LineMode, LineSource, PixelFormatRange, SmoothingFilterKernel, StackSize,
    TimerTriggerSource, TriggerSource, UserSet,
)


def test_acquisition_engine_values():
    assert AcquisitionEngine.ACQUISITION_ENGINE_2D.value == 0
    assert AcquisitionEngine.ACQUISITION_ENGINE_3D.value == 1


def test_acquisition_mode_values():
    assert AcquisitionMode.CONTINUOUS.value == 0
    assert AcquisitionMode.SINGLE_FRAME.value == 1


def test_stack_size_values():
    assert StackSize.STACK_SIZE_14.value == 14
    assert StackSize.STACK_SIZE_23.value == 23
    assert StackSize.STACK_SIZE_26.value == 26


def test_smoothing_filter_kernel_values():
    assert (SmoothingFilterKernel.THREE.value, SmoothingFilterKernel.FIVE.value,
            SmoothingFilterKernel.SEVEN.value, SmoothingFilterKernel.NINE.value) == (3, 5, 7, 9)


def test_user_set_values():
    assert [UserSet.DEFAULT.value, UserSet.DARK.value, UserSet.REFLECTIVE.value,
            UserSet.TRANSLUCENT.value, UserSet.ACCURATE.value] == [0, 1, 2, 3, 4]


def test_pixel_format_range_values():
    assert PixelFormatRange.COORD3D_ABC32F.value == 0
    assert PixelFormatRange.COORD3D_ABC16.value == 1


def test_trigger_source_values():
    assert TriggerSource.INTERNAL.value == 0
    assert TriggerSource.SOFTWARE.value == 1
    assert [TriggerSource.LINE1.value, TriggerSource.LINE2.value,
            TriggerSource.LINE3.value, TriggerSource.LINE4.value] == [2, 3, 4, 5]



def test_io_line_enums_use_line_names():
    assert EncoderResetSource.SOFTWARE.value == 0
    assert EncoderSource.DISABLED.value == 0 and SensorEnable.DISABLED.value == 0
    for enum in (EncoderResetSource, EncoderSource, SensorEnable):
        assert [enum.LINE1.value, enum.LINE2.value, enum.LINE3.value, enum.LINE4.value] == [1, 2, 3, 4]
        assert not any(name.startswith("EA") for name in enum.__members__)


def test_component_type_values():
    assert ComponentType.INTENSITY.value == 1
    assert ComponentType.RANGE.value == 4
    assert ComponentType.CONFIDENCE.value == 6


def test_chunk_id_values():
    assert ChunkId.TIMESTAMP == 0x4E545054
    assert ChunkId.CRC32 == 0x43523332
    assert ChunkId.OVERTRIGGER == 0x4F565452
    assert ChunkInfo(index=0, chunk_id=0x4E545054, size_bytes=8).chunk_id == ChunkId.TIMESTAMP


def test_engine3d_and_line_values():
    assert Engine3D.STRIPE.value == 0 and Engine3D.PHASE.value == 1
    assert LineMode.INPUT.value == 0 and LineMode.OUTPUT.value == 1
    assert [LineSource.FRAME_ACTIVE.value, LineSource.SENSOR_BUSY.value,
            LineSource.TIMER0.value] == [0, 1, 2]
    assert TimerTriggerSource.FRAME_START.value == 0 and TimerTriggerSource.FRAME_END.value == 1
    assert Decimation.OFF.value == 1 and Decimation.ON.value == 2


def test_renamed_classes_exist_and_old_names_gone():
    # New GenICam class names are exported...
    assert hasattr(PyM3DS, "LineMode") and hasattr(PyM3DS, "LineSource")
    assert hasattr(PyM3DS, "TimerTriggerSource")
    # ...and the pre-rename names are not.
    for gone in ("EALineMode", "EALineSource", "TimerSource"):
        assert not hasattr(PyM3DS, gone)
