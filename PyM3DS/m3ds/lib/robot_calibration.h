/***************************************************************************
 * robot_calibration.h
 ***************************************************************************
 *
 * Project:      Sensor3D SDK
 * Author(s):    Fabian Wagner
 * Description:  Public C API for capturing calibration data and running hand-eye robot calibration
 *
 * (c) 2026 by wenglor MEL GmbH
 *
 ***************************************************************************/

#include "defines.h"

#ifndef SENSOR3D_ROBOT_CALIBRATION_H
#define SENSOR3D_ROBOT_CALIBRATION_H
#if defined(_MSC_VER)
    #define SCANNER3D_DLL_EXPORT __declspec(dllexport)         
#else
#define SCANNER3D_DLL_EXPORT __attribute__ ((visibility ("default")))
#define _stdcall
#endif

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_InitOnlineCalibration(SensorHandle sensor);

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_InitOfflineCalibration();


extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_SaveCalibrationDataset(const char* folder_path);

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_LoadCalibrationDataset(const char* folder_path);
                                     
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_AddCalibrationTarget(const char* target_name);

// Capture Calibration Data with connected sensor
                                     
extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_CaptureCalibrationDataEuler(POSE3D_EULER* pose);

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_CaptureCalibrationDataRodrigues(POSE3D_RODRIGUES* pose);

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_CaptureCalibrationDataQuaternion(POSE3D_QUATERNIONS* pose);

// Add Calibration Data from Files

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_AddCalibrationDataEuler(const char* img_path, const char* pcl_path, POSE3D_EULER* pose);

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_AddCalibrationDataRodrigues(const char* img_path, const char* pcl_path, POSE3D_RODRIGUES* pose);

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_AddCalibrationDataQuaternion(const char* img_path, const char* pcl_path, POSE3D_QUATERNIONS* pose);

// Perform Calibration

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_Calibrate3D(const char* save_path, const CalibrationType* calib_type);

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_Calibrate2D(const char* save_path, const CalibrationType* calib_type);

// Load previously saved transformation

extern "C" SCANNER3D_DLL_EXPORT int  Sensor3D_LoadTransformation(SensorHandle sensor, const char* transformation_path);



#endif // SENSOR3D_ROBOT_CALIBRATION_H