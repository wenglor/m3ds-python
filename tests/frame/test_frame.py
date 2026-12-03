"""
Unit tests for Frame ownership/lifetime and the data-reader array logic (no hardware).
"""
from __future__ import annotations

import types

import numpy as np
import pytest

from PyM3DS import ComponentType, FrameReleasedException, SensorRetcode
from PyM3DS.m3ds._data_reader import Frame, M3DSDataReader


@pytest.fixture
def fake_lib(monkeypatch):
    """
    Replace the data-reader's module ``lib`` so Frame.release() needs no real DLL call.
    """
    lib = types.SimpleNamespace(WE_OK=SensorRetcode.OK.value)
    lib.release_calls = []
    lib.Sensor3D_ReleaseFrame = lambda handle: (lib.release_calls.append(handle), SensorRetcode.OK.value)[1]
    monkeypatch.setattr("PyM3DS.m3ds._data_reader.lib", lib)
    return lib


def test_frames_own_distinct_handles(fake_lib):
    h1, h2 = object(), object()
    f1, f2 = Frame(None, h1), Frame(None, h2)
    assert f1._handle is h1 and f2._handle is h2
    assert f1.valid and f2.valid
    # release while the fake lib is active so __del__ can't later call the real DLL
    f1.release()
    f2.release()


def test_release_is_idempotent(fake_lib):
    f = Frame(None, object())
    assert f.valid
    f.release()
    assert not f.valid
    f.release()  # no-op, no second DLL call
    assert len(fake_lib.release_calls) == 1


def test_context_manager_releases_on_exit(fake_lib):
    handle = object()
    with Frame(None, handle) as f:
        assert f.valid
    assert not f.valid
    assert fake_lib.release_calls == [handle]


def test_access_after_release_raises(fake_lib, reader):
    f = Frame(reader, object())
    f.release()
    for accessor in (f.get_range, f.get_intensity, f.get_confidence, f.get_id, f.get_size,
                     f.list_components, f.list_chunks, f.get_raw):
        with pytest.raises(FrameReleasedException):
            accessor()


# ---- data-reader array layout / reuse-array validation (pure, no SDK) -----------

@pytest.fixture
def reader():
    return M3DSDataReader(connection=object())


def test_layout_range_is_float32_xyz(reader, make_component_info):
    info = make_component_info(ComponentType.RANGE.value, width=2, height=3, data_size_bytes=2 * 3 * 3 * 4)
    dtype, shape = reader._component_array_layout(info)
    assert dtype == np.dtype(np.float32)
    assert shape == (6, 3)


def test_layout_intensity_is_uint16(reader, make_component_info):
    info = make_component_info(ComponentType.INTENSITY.value, data_size_bytes=20)
    dtype, shape = reader._component_array_layout(info)
    assert dtype == np.dtype(np.uint16)
    assert shape == (10,)


def test_layout_confidence_uses_firmware_bit_depth(reader, make_component_info):
    info = make_component_info(ComponentType.CONFIDENCE.value, data_size_bytes=12, bits_per_pixel=8)
    dtype, shape = reader._component_array_layout(info)
    assert dtype == np.dtype(np.uint8)
    assert shape == (12,)


def test_reuse_array_accepts_matching_array():
    arr = np.empty((10, 3), dtype=np.float32)
    M3DSDataReader._check_reuse_array(arr, np.dtype(np.float32), (10, 3))  # no raise


def test_reuse_array_rejects_non_ndarray():
    with pytest.raises(TypeError):
        M3DSDataReader._check_reuse_array([1, 2, 3], np.dtype(np.float32), (3,))


def test_reuse_array_rejects_wrong_dtype():
    arr = np.empty((10, 3), dtype=np.float64)
    with pytest.raises(ValueError):
        M3DSDataReader._check_reuse_array(arr, np.dtype(np.float32), (10, 3))


def test_reuse_array_rejects_wrong_shape():
    arr = np.empty((9, 3), dtype=np.float32)
    with pytest.raises(ValueError):
        M3DSDataReader._check_reuse_array(arr, np.dtype(np.float32), (10, 3))


def test_reuse_array_rejects_non_contiguous():
    arr = np.empty((10, 6), dtype=np.float32)[:, ::2]
    with pytest.raises(ValueError):
        M3DSDataReader._check_reuse_array(arr, np.dtype(np.float32), (10, 3))


def test_reuse_array_rejects_readonly():
    arr = np.empty((10, 3), dtype=np.float32)
    arr.flags.writeable = False
    with pytest.raises(ValueError):
        M3DSDataReader._check_reuse_array(arr, np.dtype(np.float32), (10, 3))


def test_component_by_type_missing_raises(reader, monkeypatch, make_component_info):
    from PyM3DS import ComponentNotFoundException
    # Frame has only an intensity component; asking for range must raise.
    monkeypatch.setattr(reader, "_enumerate_components",
                        lambda handle: [make_component_info(ComponentType.INTENSITY.value)])
    with pytest.raises(ComponentNotFoundException):
        reader._component_info_by_type(ComponentType.RANGE, handle=None)


# ---- get_confidence -------------------------------------------------------------

_CONFIDENCE = np.arange(12, dtype=np.uint8)


@pytest.fixture
def confidence_frame(fake_lib, reader, monkeypatch, make_component_info):
    """
    A Frame whose fake SDK holds an intensity and an 8-bit confidence component.
    """
    import ctypes

    intensity = make_component_info(ComponentType.INTENSITY.value, data_size_bytes=24)
    intensity.index = 0
    confidence = make_component_info(ComponentType.CONFIDENCE.value, width=4, height=3,
                                     data_size_bytes=_CONFIDENCE.nbytes, bits_per_pixel=8)
    confidence.index = 1
    components = [intensity, confidence]
    monkeypatch.setattr(reader, "_enumerate_components", lambda handle: list(components))

    def _read(handle, index, buffer, size):
        assert index == 1 and size == _CONFIDENCE.nbytes
        ctypes.memmove(buffer, _CONFIDENCE.ctypes.data, size)
        return SensorRetcode.OK.value

    fake_lib.Sensor3D_FrameGetComponentDataByIndex = _read
    frame = Frame(reader, object())
    yield frame, components
    frame.release()


def test_get_confidence_matches_component_by_type(confidence_frame):
    frame, _ = confidence_frame
    confidence = frame.get_confidence()
    assert confidence.dtype == np.uint8
    np.testing.assert_array_equal(confidence, _CONFIDENCE)
    np.testing.assert_array_equal(confidence, frame.get_component_by_type(ComponentType.CONFIDENCE))


def test_get_confidence_reuse_array(confidence_frame):
    frame, _ = confidence_frame
    buffer = np.zeros(_CONFIDENCE.shape, dtype=np.uint8)
    assert frame.get_confidence(reuse_array=buffer) is buffer
    np.testing.assert_array_equal(buffer, _CONFIDENCE)
    with pytest.raises(ValueError):
        frame.get_confidence(reuse_array=np.zeros(_CONFIDENCE.shape, dtype=np.uint16))


def test_get_confidence_missing_raises(confidence_frame):
    from PyM3DS import ComponentNotFoundException
    frame, components = confidence_frame
    del components[1]
    with pytest.raises(ComponentNotFoundException):
        frame.get_confidence()
