# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 wenglor MEL GmbH
SPDX-License-Identifier: MIT
"""

from ctypes import (
    POINTER, c_char_p, c_int, c_int32, c_uint, c_ulonglong, c_void_p,
)

from .structures import ComponentInfo, DeviceInfo

FUNCTIONS = {
    # region Connection
    "Sensor3D_Connect": {
        "argtypes": [c_char_p, c_int32],
        "restype": c_void_p,
    },

    "Sensor3D_Disconnect": {
        "argtypes": [c_void_p],
        "restype": c_int,
    },

    "Sensor3D_GetSensorStatus": {
        "argtypes": [c_void_p, POINTER(c_int)],
        "restype": c_int,
    },

    "Sensor3D_GetVersion": {
        "argtypes": [c_char_p, c_int],
        "restype": c_int,
    },
    # endregion

    # region Settings Configuration
    "Sensor3D_ReadData": {
        "argtypes": [c_void_p, c_char_p, c_char_p, c_int],
        "restype": c_int,
    },

    "Sensor3D_WriteData": {
        "argtypes": [c_void_p, c_char_p],
        "restype": c_int,
    },
    # endregion

    # region Discovery
    "Sensor3D_GetDeviceInfo": {
        "argtypes": [c_int, POINTER(DeviceInfo)],
        "restype": c_int,
    },

    "Sensor3D_SetupDeviceNetwork": {
        "argtypes": [c_char_p, c_char_p, c_char_p, c_char_p, c_char_p, c_char_p],
        "restype": c_int,
    },

    "Sensor3D_UpdateDeviceList": {
        "argtypes": [POINTER(c_int)],
        "restype": c_int,
    },
    # endregion

    # region Read Out Frame
    "Sensor3D_GetFrame": {
        "argtypes": [c_void_p, POINTER(c_void_p), c_int],
        "restype": c_int,
    },

    "Sensor3D_ReleaseFrame": {
        "argtypes": [c_void_p],
        "restype": c_int,
    },
    # endregion

    # region Extract Data from Frame
    "Sensor3D_FrameGetRange": {
        "argtypes": [c_void_p, c_void_p, c_uint],
        "restype": c_int,
    },

    "Sensor3D_FrameGetIntensity": {
        "argtypes": [c_void_p, c_void_p, c_uint],
        "restype": c_int,
    },

    "Sensor3D_FrameGetComponentData": {
        "argtypes": [c_void_p, c_int, c_void_p, c_uint],
        "restype": c_int,
    },

    "Sensor3D_FrameGetComponentDataByIndex": {
        "argtypes": [c_void_p, c_uint, c_void_p, c_uint],
        "restype": c_int,
    },

    "Sensor3D_FrameGetRawData": {
        "argtypes": [c_void_p, c_void_p, c_uint],
        "restype": c_int,
    },

    "Sensor3D_FrameGetChunkData": {
        "argtypes": [c_void_p, c_int, c_void_p, c_uint],
        "restype": c_int,
    },

    "Sensor3D_FrameGetChunkDataByIndex": {
        "argtypes": [c_void_p, c_uint, c_void_p, c_uint],
        "restype": c_int,
    },
    # endregion

    # region Query Frame Information
    "Sensor3D_FrameGetDataSizeBytes": {
        "argtypes": [c_void_p, POINTER(c_ulonglong)],
        "restype": c_int,
    },

    "Sensor3D_FrameGetID": {
        "argtypes": [c_void_p, POINTER(c_ulonglong)],
        "restype": c_int,
    },

    "Sensor3D_FrameGetNrComponents": {
        "argtypes": [c_void_p, POINTER(c_uint)],
        "restype": c_int,
    },

    "Sensor3D_FrameGetComponentInfo": {
        "argtypes": [c_void_p, c_int, POINTER(ComponentInfo)],
        "restype": c_int,
    },

    "Sensor3D_FrameGetComponentInfoByIndex": {
        "argtypes": [c_void_p, c_uint, POINTER(ComponentInfo)],
        "restype": c_int,
    },

    "Sensor3D_FrameGetNrChunks": {
        "argtypes": [c_void_p, POINTER(c_uint)],
        "restype": c_int,
    },

    "Sensor3D_FrameGetChunkInfo": {
        "argtypes": [c_void_p, c_int, POINTER(c_uint), POINTER(c_uint)],
        "restype": c_int,
    },

    "Sensor3D_FrameGetChunkInfoByIndex": {
        "argtypes": [c_void_p, c_uint, POINTER(c_int), POINTER(c_uint)],
        "restype": c_int,
    },
    # endregion

    # region Callbacks
    "Sensor3D_RegisterFrameCallback": {
        "argtypes": [c_void_p, c_void_p, c_void_p],
        "restype": c_int,
    },

    "Sensor3D_UnregisterFrameCallback": {
        "argtypes": [c_void_p],
        "restype": c_int,
    },
    # endregion
}

CONSTANTS = {

    "SENSOR_DISCONNECTED": {
        "default": 0x0,
    },

    "SENSOR_CONNECTED": {
        "default": 0x1,
    },

    # Return Codes (success + error codes)
    "WE_OK": {"default": 0},

    "WE_ERR_INVALID_HANDLE": {"default": -1},
    "WE_ERR_NOT_CONNECTED": {"default": -2},
    "WE_ERR_TIMEOUT": {"default": -3},
    "WE_ERR_UNHANDLED": {"default": -4},

    "WE_ERR_ARGUMENT_NULLPTR": {"default": -101},
    "WE_ERR_ARGUMENT_OUT_OF_RANGE": {"default": -102},
    "WE_ERR_ARGUMENT_INVALID": {"default": -103},
    "WE_ERR_RETURN_BUFFER_TOO_SMALL": {"default": -104},
    "WE_ERR_FEATURE_NOT_FOUND": {"default": -105},
    "WE_ERR_FEATURE_NOT_WRITEABLE": {"default": -106},
    "WE_ERR_FEATURE_NOT_READABLE": {"default": -107},
    "WE_ERR_DEVICE_BUSY": {"default": -108},
    "WE_ERR_FEATURE_NOT_AVAILABLE": {"default": -109},

    "WE_ERR_SOCKET_COMMUNICATION": {"default": -201},
    "WE_ERR_DATA_NOT_AVAILABLE": {"default": -202},
    "WE_ERR_NOT_AUTHORIZED": {"default": -203},
    "WE_ERR_PROTOCOL_ERROR": {"default": -204},

    "WE_ERR_DATA_STREAM_ERROR": {"default": -301},
    "WE_ERR_DATA_CORRUPTION": {"default": -302},
    "WE_ERR_PROCESSING_FAILED": {"default": -303},
    "WE_ERR_INSUFFICIENT_MEMORY": {"default": -304},

    "WE_ERR_FILE_NOT_FOUND": {"default": -401},
    "WE_ERR_FILE_ACCESS_DENIED": {"default": -402},
    "WE_ERR_FILE_WRITE_ERROR": {"default": -403},
    "WE_ERR_FILE_READ_ERROR": {"default": -404},
    "WE_ERR_FILE_FORMAT_INVALID": {"default": -405},

    "WE_ERR_CALIBRATION_FAILED": {"default": -501},
    "WE_ERR_CALIBRATION_DATA_INVALID": {"default": -502},
    "WE_ERR_CALIBRATION_NOT_FOUND": {"default": -503},

    # Frame component / chunk IDs
    "POINTCLOUD_ABC32F": {
        "default": 0x026000C0,
    },
    "INTENSITY_MONO12": {
        "default": 0x01100005,
    },
    "CONFIDENCE_8": {
        "default": 0x010800C6,
    },
    "CHUNK_TIMESTAMP": {
        "default": 0x4E545054,
    },
    "CHUNK_CRC32": {
        "default": 0x43523332,
    },
    "CHUNK_OVERTRIGGER": {
        "default": 0x4F565452,
    },
}
