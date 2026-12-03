# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from ctypes import (CFUNCTYPE, byref, c_int, c_int32, c_uint, c_uint8,
                    c_ulonglong, c_void_p, cast)
from typing import Callable, Iterator

import numpy as np

from ._models import ChunkInfo
from ._sdk import SensorRetcode, check_retcode, lib
from .enums import ComponentType
from .exceptions import (ComponentNotFoundException, FrameReleasedException,
                         NotConnectedException)
from .structures import ComponentInfo

__all__ = ["Frame", "M3DSDataReader"]

# SDK frame callback signature (defines.h): void (*FrameCallback)(FrameHandle handle, void* userdata).
_FRAME_CALLBACK = CFUNCTYPE(None, c_void_p, c_void_p)


class M3DSDataReader:
    """
    Owns frame acquisition for the M3DS sensor.

    The private frame-introspection helpers (``_enumerate_*``, ``_*_info``, ``_read_*``) operate on
    an open frame's handle, which is passed in explicitly. Frames are obtained through
    ``M3DS.frame()`` or a registered frame callback; each Frame supplies its own handle and exposes
    the public ``get_*``/``list_*`` accessors.
    """

    # Maps a component's reported bits-per-pixel to the matching NumPy unsigned
    # integer dtype, so single-channel components (e.g. confidence) are decoded
    # at whatever depth the firmware advertises instead of a hardcoded width.
    _BITS_TO_UINT_DTYPE = {8: np.uint8, 16: np.uint16, 32: np.uint32, 64: np.uint64}

    def __init__(self, connection) -> None:
        self._connection = connection
        self._lib = lib
        self._logger = logging.getLogger(__name__)

        self._frame_callback = None  # retained CFUNCTYPE trampoline while a callback is registered

        # All frame data buffers are allocated per frame from each component's
        # reported size; nothing is pre-allocated here.

    @staticmethod
    def _check(response: int) -> None:
        """
        Raise LowLevelException on any non-OK SDK return code.
        """
        check_retcode(SensorRetcode(response))

    def _acquire_frame(self, timeout: int) -> "Frame":
        """
        Pull the next frame and hand its freshly owned handle to a new Frame.
        """
        if not self._connection.handle:
            raise NotConnectedException

        handle = c_void_p()
        timeout_c = c_int32(timeout)
        response = lib.Sensor3D_GetFrame(self._connection.handle, byref(handle), timeout_c)
        if response != lib.WE_OK:
            check_retcode(SensorRetcode(response))
        return Frame(self, handle)

    def _chunk_info(self, index: int, handle) -> ChunkInfo:
        chunk_id = c_int()
        size_bytes = c_uint()
        self._check(lib.Sensor3D_FrameGetChunkInfoByIndex(handle, index, byref(chunk_id), byref(size_bytes)))
        # The SDK types chunk_id as a signed int*, but chunk tags are unsigned; normalize so it
        # compares equal to ChunkId.
        return ChunkInfo(index=index, chunk_id=chunk_id.value & 0xFFFFFFFF, size_bytes=size_bytes.value)

    def _component_info(self, index: int, handle) -> ComponentInfo:
        info = ComponentInfo()
        self._check(lib.Sensor3D_FrameGetComponentInfoByIndex(handle, index, byref(info)))
        return info

    def _component_info_by_type(self, ctype: ComponentType, handle) -> ComponentInfo:
        # Resolve a component by its semantic ComponentInfo.type_id (1=Intensity, 4=Range,
        # 6=Confidence) by enumerating the frame.
        # The SDK's by-format lookup (Sensor3D_FrameGetComponentInfo) keys on the pixel FORMAT
        # (e.g. CONFIDENCE_8), not type_id, and those formats change across firmware revisions
        # (e.g. confidence 16- -> 8-bit); matching on type_id keeps the by-type accessors stable.
        # A frame that lacks the type raises ComponentNotFoundException rather than a low-level error.
        for info in self._enumerate_components(handle):
            if info.type_id == ctype.value:
                return info
        raise ComponentNotFoundException(ctype.name)

    def _component_array_layout(self, info: ComponentInfo) -> tuple[np.dtype, tuple[int, ...]]:
        # The numpy (dtype, shape) that holds this component — the layout the SDK writes into for a
        # zero-copy read: the range plane as float32 XYZ triples, intensity as 16-bit mono, any other
        # single-channel component at its firmware bit depth (flat).
        if info.type_id == ComponentType.RANGE.value:
            return np.dtype(np.float32), (info.width * info.height, 3)
        if info.type_id == ComponentType.INTENSITY.value:
            return np.dtype(np.uint16), (info.data_size_bytes // np.dtype(np.uint16).itemsize,)
        dtype = self._dtype_for(info)
        return dtype, (info.data_size_bytes // dtype.itemsize,)

    @classmethod
    def _dtype_for(cls, info: ComponentInfo) -> np.dtype:
        """
        Return the NumPy unsigned-int dtype matching the component's bit depth.
        """
        dtype = cls._BITS_TO_UINT_DTYPE.get(info.bits_per_pixel)
        if dtype is None:
            raise ValueError(
                f"Unsupported bits_per_pixel={info.bits_per_pixel} for component type_id={info.type_id}"
            )
        return np.dtype(dtype)

    def _enumerate_chunks(self, handle) -> list[ChunkInfo]:
        count = c_uint()
        self._check(lib.Sensor3D_FrameGetNrChunks(handle, byref(count)))
        return [self._chunk_info(i, handle) for i in range(count.value)]

    def _enumerate_components(self, handle) -> list[ComponentInfo]:
        count = c_uint()
        self._check(lib.Sensor3D_FrameGetNrComponents(handle, byref(count)))
        return [self._component_info(i, handle) for i in range(count.value)]

    def _frame_id(self, handle) -> int:
        """
        Monotonic frame identifier (Sensor3D_FrameGetID).
        """
        frame_id = c_ulonglong()
        self._check(lib.Sensor3D_FrameGetID(handle, byref(frame_id)))
        return frame_id.value

    def _frame_size(self, handle) -> int:
        """
        Total data size of the frame in bytes (Sensor3D_FrameGetDataSizeBytes).
        """
        size = c_ulonglong()
        self._check(lib.Sensor3D_FrameGetDataSizeBytes(handle, byref(size)))
        return size.value

    def _read_chunk_data(self, chunk_id: int, handle) -> bytes:
        """
        Read one chunk's raw bytes by id, sized from its reported size.
        """
        index = c_uint()
        size_bytes = c_uint()
        self._check(lib.Sensor3D_FrameGetChunkInfo(handle, chunk_id, byref(index), byref(size_bytes)))
        buffer = (c_uint8 * size_bytes.value)()
        self._check(lib.Sensor3D_FrameGetChunkData(handle, chunk_id, buffer, size_bytes.value))
        return bytes(buffer)

    def _read_chunk_data_by_index(self, index: int, handle) -> bytes:
        """
        Read one chunk's raw bytes by index (Sensor3D_FrameGetChunkDataByIndex).
        """
        info = self._chunk_info(index, handle)
        buffer = (c_uint8 * info.size_bytes)()
        self._check(lib.Sensor3D_FrameGetChunkDataByIndex(handle, index, buffer, info.size_bytes))
        return bytes(buffer)

    @staticmethod
    def _check_reuse_array(reuse_array: np.ndarray, dtype: np.dtype, shape: tuple[int, ...]) -> None:
        """
        Reject a caller-supplied reuse array the SDK cannot safely write the component into.
        """
        if not isinstance(reuse_array, np.ndarray):
            raise TypeError(
                f"The reuse array must be a NumPy array (for example from numpy.empty), "
                f"but got {type(reuse_array).__name__}."
            )
        if reuse_array.dtype != dtype:
            raise ValueError(
                f"The reuse array has the wrong element type: it is {reuse_array.dtype} but this "
                f"data is {dtype}."
            )
        if tuple(reuse_array.shape) != tuple(shape):
            raise ValueError(
                f"The reuse array has the wrong shape: it is {tuple(reuse_array.shape)} but this "
                f"data needs {tuple(shape)}."
            )
        if not reuse_array.flags.c_contiguous:
            raise ValueError(
                "The reuse array must be stored contiguously in memory; make it with "
                "numpy.empty(...) or pass numpy.ascontiguousarray(your_array)."
            )
        if not reuse_array.flags.writeable:
            raise ValueError("The reuse array is read-only; it must be writable.")

    def _read_component_into(self, info: ComponentInfo, handle, reuse_array: np.ndarray | None = None) -> np.ndarray:
        """
        Read one component by index straight into a numpy array (zero-copy: the SDK writes into the
        array's buffer, with no intermediate bytes copy).

        Allocates an array of the component's native layout when reuse_array is None; otherwise
        validates the caller's array and writes into it, letting a capture loop reuse one array across
        frames. Resolves by index rather than the SDK's by-format Sensor3D_FrameGetComponentData, so
        by-type and by-index reads stay consistent and robust to firmware pixel-format changes.
        """
        dtype, shape = self._component_array_layout(info)
        if reuse_array is None:
            reuse_array = np.empty(shape, dtype=dtype)
        else:
            self._check_reuse_array(reuse_array, dtype, shape)
        if reuse_array.nbytes != info.data_size_bytes:
            raise ValueError(
                f"This frame component needs a {info.data_size_bytes}-byte array but the "
                f"array is {reuse_array.nbytes} bytes."
            )
        self._check(lib.Sensor3D_FrameGetComponentDataByIndex(
            handle, info.index, reuse_array.ctypes.data_as(c_void_p), info.data_size_bytes))
        return reuse_array

    def _read_raw_data(self, handle) -> bytes:
        """
        Read the whole frame's raw payload (Sensor3D_FrameGetRawData), sized from _frame_size.
        """
        size = self._frame_size(handle)
        buffer = (c_uint8 * size)()
        self._check(lib.Sensor3D_FrameGetRawData(handle, buffer, size))
        return bytes(buffer)

    @contextmanager
    def frame(self, timeout: int = 1000) -> Iterator["Frame"]:
        """
        Open the next frame and yield a Frame whose accessors all read that same frame; the frame
        is released when the context exits."""
        frame = self._acquire_frame(timeout)
        try:
            yield frame
        finally:
            frame.release()

    def register_frame_callback(self, callback: Callable[["Frame"], None]) -> None:
        """
        Register `callback`, invoked once per delivered frame with a Frame for that frame. The
        frame is released back to the SDK after the callback returns, so the Frame is valid only for
        the duration of the call and must not be retained. PyM3DS retains the CFUNCTYPE trampoline for
        the registration's lifetime so it is not garbage-collected while the SDK holds the pointer."""
        if not self._connection.handle:
            raise NotConnectedException

        def _on_frame_delivered(frame_handle, _userdata):
            # The SDK pushes frame ownership to the caller: the Frame owns the pushed handle and is
            # released in a finally so a throwing user callback still frees it; otherwise the DLL's
            # frame pool is exhausted and Sensor3D_GetFrame eventually returns INSUFFICIENT_MEMORY (-304).
            frame = Frame(self, frame_handle)
            try:
                callback(frame)
            except Exception:  # never let a Python exception unwind into the SDK's C caller
                self._logger.exception("Frame callback raised")
            finally:
                try:
                    frame.release()
                except Exception:
                    self._logger.exception("Sensor3D_ReleaseFrame failed in frame callback")

        c_callback = _FRAME_CALLBACK(_on_frame_delivered)
        self._frame_callback = c_callback  # keep a reference alive for as long as it is registered
        self._check(lib.Sensor3D_RegisterFrameCallback(self._connection.handle, cast(c_callback, c_void_p), None))

    def unregister_frame_callback(self) -> None:
        """
        Remove the registered frame callback; no further invocations occur after this returns.
        """
        if not self._connection.handle:
            raise NotConnectedException
        self._check(lib.Sensor3D_UnregisterFrameCallback(self._connection.handle))
        self._frame_callback = None


class Frame:
    """
    Read-only accessors over one open SDK frame, which the Frame owns.

    Each Frame owns the handle from a single Sensor3D_GetFrame (pull) or the handle delivered to a
    frame callback (push); handles are never shared between Frames. All accessors read that one
    frame, so by-type and by-index reads, the raw payload, the reported size and the frame id are
    mutually consistent.

    A Frame is a context manager and releases its frame on exit::

        with sensor.frame() as f:
            rng = f.get_range()

    Used without a ``with`` block, call ``release()`` when done; it is idempotent. Accessing a Frame
    after release raises FrameReleasedException. A Frame is valid only while its frame is open and
    must not be retained beyond the ``with`` block or the frame callback that produced it.
    """

    def __init__(self, reader: "M3DSDataReader", handle) -> None:
        self._reader = reader
        self._handle = handle

    def __enter__(self) -> "Frame":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()

    def __del__(self) -> None:
        # Safety net for a Frame that was neither used as a context manager nor released explicitly,
        # so the SDK frame pool is not leaked. Best-effort; never raise from __del__.
        try:
            self.release()
        except Exception:
            pass

    @property
    def _hnd(self):
        # Guard every access: a released Frame no longer owns a frame and must not touch the SDK.
        if self._handle is None:
            raise FrameReleasedException
        return self._handle

    @property
    def valid(self) -> bool:
        """
        Whether this Frame still owns its SDK frame.

        Returns
        -------
        bool
            True while the frame is open, False once released.
        """
        return self._handle is not None

    def release(self) -> None:
        """
        Release this frame back to the SDK. Idempotent: a second call is a no-op.

        Raises
        ------
        LowLevelException
            If the SDK reports a non-OK return code while releasing the frame.
        """
        handle, self._handle = self._handle, None
        if handle is None:
            return
        response = lib.Sensor3D_ReleaseFrame(handle)
        if response != lib.WE_OK:
            check_retcode(SensorRetcode(response))

    def get_chunk_by_id(self, chunk_id: int) -> bytes:
        """
        Read one metadata chunk's raw bytes, addressed by its chunk id.

        Parameters
        ----------
        chunk_id : int
            The semantic chunk id, e.g. ChunkId.TIMESTAMP.

        Returns
        -------
        bytes
            The chunk's raw bytes.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._read_chunk_data(chunk_id, self._hnd)

    def get_chunk_by_index(self, index: int) -> bytes:
        """
        Read one metadata chunk's raw bytes, addressed by index.

        Parameters
        ----------
        index : int
            The chunk's index within the frame.

        Returns
        -------
        bytes
            The chunk's raw bytes.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._read_chunk_data_by_index(index, self._hnd)

    def get_component_by_index(self, index: int, reuse_array: np.ndarray | None = None) -> np.ndarray:
        """
        Read one component's data, addressed by index.

        Parameters
        ----------
        index : int
            The component's index within the frame.
        reuse_array : numpy.ndarray, optional
            A pre-allocated array to read into and reuse across frames, skipping a per-frame
            allocation. It must match this component's dtype and shape (see
            get_component_info_by_index) and be a writable, C-contiguous array (e.g. from
            numpy.empty). Omit it to get a fresh array.

        Returns
        -------
        numpy.ndarray
            The component's data. RANGE is float32 of shape (N, 3); INTENSITY is uint16 of
            shape (N,); other single-channel components are unsigned ints at their firmware
            bit depth.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        TypeError or ValueError
            If `reuse_array` is not a writable, C-contiguous NumPy array matching the
            component's dtype and shape.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        handle = self._hnd
        info = self._reader._component_info(index, handle)
        return self._reader._read_component_into(info, handle, reuse_array)

    def get_component_by_type(self, component_type: ComponentType, reuse_array: np.ndarray | None = None) -> np.ndarray:
        """
        Read one component's data, addressed by its semantic type; equivalent to the by-index
        read of the same component.

        Parameters
        ----------
        component_type : ComponentType
            The semantic component to read (RANGE, INTENSITY, CONFIDENCE).
        reuse_array : numpy.ndarray, optional
            A pre-allocated array to read into and reuse across frames (see get_component_by_index).

        Returns
        -------
        numpy.ndarray
            The component's data (see get_component_by_index for dtypes and shapes).

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        ComponentNotFoundException
            If the frame does not contain the requested component type.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        handle = self._hnd
        info = self._reader._component_info_by_type(component_type, handle)
        return self._reader._read_component_into(info, handle, reuse_array)

    def get_component_info_by_index(self, index: int) -> ComponentInfo:
        """
        Look up a component's descriptor by index.

        Parameters
        ----------
        index : int
            The component's index within the frame.

        Returns
        -------
        ComponentInfo
            The descriptor for the component at `index`.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._component_info(index, self._hnd)

    def get_component_info_by_type(self, component_type: ComponentType) -> ComponentInfo:
        """
        Look up a component's descriptor by its semantic type.

        Parameters
        ----------
        component_type : ComponentType
            The semantic component to look up.

        Returns
        -------
        ComponentInfo
            The descriptor for the matching component.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        ComponentNotFoundException
            If the frame does not contain the requested component type.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._component_info_by_type(component_type, self._hnd)

    def get_confidence(self, reuse_array: np.ndarray | None = None) -> np.ndarray:
        """
        The confidence plane of this frame at the bit depth the firmware reports; equivalent to
        get_component_by_type(ComponentType.CONFIDENCE).

        Parameters
        ----------
        reuse_array : numpy.ndarray, optional
            A pre-allocated array of the component's dtype and shape to read into and reuse across
            frames (see get_component_by_index).

        Returns
        -------
        numpy.ndarray
            Unsigned-int array of shape (N,); the dtype follows the component's bits_per_pixel
            (e.g. uint8 for 8-bit confidence).

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        ComponentNotFoundException
            If the frame has no confidence component.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self.get_component_by_type(ComponentType.CONFIDENCE, reuse_array)

    def get_id(self) -> int:
        """
        This frame's identifier; strictly increases across successively delivered frames.

        Returns
        -------
        int
            The monotonic frame id.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._frame_id(self._hnd)

    def get_intensity(self, reuse_array: np.ndarray | None = None) -> np.ndarray:
        """
        The intensity plane of this frame as 16-bit mono; equivalent to
        get_component_by_type(ComponentType.INTENSITY).

        Parameters
        ----------
        reuse_array : numpy.ndarray, optional
            A pre-allocated uint16 array to read into and reuse across frames
            (see get_component_by_index).

        Returns
        -------
        numpy.ndarray
            uint16 array of shape (N,).

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        ComponentNotFoundException
            If the frame has no intensity component.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self.get_component_by_type(ComponentType.INTENSITY, reuse_array)

    def get_range(self, reuse_array: np.ndarray | None = None) -> np.ndarray:
        """
        The range plane of this frame as float32 XYZ triples; equivalent to
        get_component_by_type(ComponentType.RANGE).

        Parameters
        ----------
        reuse_array : numpy.ndarray, optional
            A pre-allocated (N, 3) float32 array to read into and reuse across frames
            (see get_component_by_index).

        Returns
        -------
        numpy.ndarray
            float32 array of shape (N, 3), one XYZ coordinate per point.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        ComponentNotFoundException
            If the frame has no range component.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self.get_component_by_type(ComponentType.RANGE, reuse_array)

    def get_raw(self) -> bytes:
        """
        The whole frame's raw payload; its length equals get_size().

        Returns
        -------
        bytes
            The raw frame payload.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._read_raw_data(self._hnd)

    def get_size(self) -> int:
        """
        Total frame data size in bytes; equals the sum of the components' data_size_bytes.

        Returns
        -------
        int
            The frame's total size in bytes.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._frame_size(self._hnd)

    def list_chunks(self) -> list[ChunkInfo]:
        """
        Describe every metadata chunk of this frame.

        Returns
        -------
        list[ChunkInfo]
            One ChunkInfo per metadata chunk.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._enumerate_chunks(self._hnd)

    def list_components(self) -> list[ComponentInfo]:
        """
        Describe every data component of this frame.

        Returns
        -------
        list[ComponentInfo]
            One ComponentInfo per data component.

        Raises
        ------
        FrameReleasedException
            If the Frame has been released.
        LowLevelException
            If the SDK reports a non-OK return code.
        """
        return self._reader._enumerate_components(self._hnd)
