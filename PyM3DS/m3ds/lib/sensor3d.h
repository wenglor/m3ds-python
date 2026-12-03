/***************************************************************************
 * sensor3d.h
 ***************************************************************************
 *
 * Project:      Sensor3D SDK
 * Author(s):    Julia Bichler
 * Description:  Public C API for connecting to, configuring, and acquiring frames
 *               from the 3D sensor
 *
 * (c) 2026 by wenglor MEL GmbH
 *
 ***************************************************************************/

#ifndef SENSOR3D_H
#define SENSOR3D_H

#include "defines.h"

#if defined(_MSC_VER)
    #define SCANNER3D_DLL_EXPORT __declspec(dllexport)
#else
    #define SCANNER3D_DLL_EXPORT __attribute__ ((visibility ("default")))
    #define _stdcall
#endif

//Connection 

extern "C" SCANNER3D_DLL_EXPORT SensorHandle Sensor3D_Connect(const char* ip, int timeout);
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_Disconnect(SensorHandle sensor);
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_GetSensorStatus(SensorHandle sensor, int* status);
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_GetVersion(char* buffer, int size);

//Settings Configuration

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_ReadData(SensorHandle sensor, const char* feature_name, char* buffer, int size);
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_WriteData(SensorHandle sensor, const char* buffer);

//Device Discovery
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_UpdateDeviceList(int* device_count);
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_GetDeviceInfo(int device_index, DeviceInfo* device_info);
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_SetupDeviceNetwork(const char* articleNumber, const char* serialNumber, const char * ip, const char * mask, const char * gateway, const char * userDefinedName);

// Read Out Frame
extern "C" SCANNER3D_DLL_EXPORT int Sensor3D_GetFrame(SensorHandle sensor, FrameHandle* frame, int timeout_ms);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_ReleaseFrame(FrameHandle frame);

// Extract Data from Frame
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetRange(FrameHandle frame, unsigned char* buffer, unsigned int buffer_len);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetIntensity(FrameHandle frame, unsigned char* buffer, unsigned int buffer_len);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetComponentData(FrameHandle frame, int component_format, unsigned char* buffer, unsigned int buffer_len);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetComponentDataByIndex(FrameHandle frame, unsigned int component_index, unsigned char* buffer, unsigned int buffer_len);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetChunkData(FrameHandle frame, int chunk_id, unsigned char* buffer, unsigned int buffer_len);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetChunkDataByIndex(FrameHandle frame, unsigned int chunk_index, unsigned char* buffer, unsigned int buffer_len);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetRawData(FrameHandle frame, unsigned char* buffer, unsigned int buffer_len);


// Query Frame Information
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetID(FrameHandle frame, unsigned long long* frame_id);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetNrComponents(FrameHandle frame, unsigned int* nr_components);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetComponentInfo(FrameHandle frame, int component_format, ComponentInfo* info);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetComponentInfoByIndex(FrameHandle frame, unsigned int component_index, ComponentInfo* info);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetNrChunks(FrameHandle frame, unsigned int* nr_chunks);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetChunkInfo(FrameHandle frame, int chunk_id, unsigned int* chunk_index, unsigned int* size_bytes);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetChunkInfoByIndex(FrameHandle frame, unsigned int chunk_index, int* chunk_id, unsigned int* size_bytes);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_FrameGetDataSizeBytes(FrameHandle frame, unsigned long long* data_size_bytes);

//Callbacks
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_RegisterFrameCallback(SensorHandle sensor, FrameCallback cb, void* userdata);
extern "C" SCANNER3D_DLL_EXPORT int	Sensor3D_UnregisterFrameCallback(SensorHandle sensor);



#endif // SENSOR3D_H
