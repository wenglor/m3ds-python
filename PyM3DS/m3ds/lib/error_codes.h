/***************************************************************************
 * error_codes.h
 ***************************************************************************
 *
 * Project:      Sensor3D SDK
 * Author(s):    Fabian Wagner
 * Description:  Public SDKError type and the SDK error code namespace,
 *               plus the IsSuccess/IsError helper functions
 *
 * (c) 2026 by wenglor MEL GmbH
 *
 ***************************************************************************/

#ifndef SENSOR3D_ERROR_CODES_H
#define SENSOR3D_ERROR_CODES_H

#include <string>
 


// Success codes
#define WE_OK						0

// General error codes
#define WE_ERR_INVALID_HANDLE				-1
#define WE_ERR_NOT_CONNECTED				-2
#define WE_ERR_TIMEOUT						-3
#define WE_ERR_UNHANDLED					-4

// Configuration error codes
#define WE_ERR_ARGUMENT_NULLPTR				-101
#define WE_ERR_ARGUMENT_OUT_OF_RANGE		-102
#define WE_ERR_ARGUMENT_INVALID				-103
#define WE_ERR_RETURN_BUFFER_TOO_SMALL		-104
#define WE_ERR_FEATURE_NOT_FOUND			-105
#define WE_ERR_FEATURE_NOT_WRITEABLE		-106
#define WE_ERR_FEATURE_NOT_READABLE			-107
#define WE_ERR_DEVICE_BUSY					-108
#define WE_ERR_FEATURE_NOT_AVAILABLE		-109


// Communication error codes
#define WE_ERR_SOCKET_COMMUNICATION			-201
#define WE_ERR_DATA_NOT_AVAILABLE			-202
#define WE_ERR_NOT_AUTHORIZED				-203
#define WE_ERR_PROTOCOL_ERROR				-204

// Data processing error codes
#define WE_ERR_DATA_STREAM_ERROR			-301
#define WE_ERR_DATA_CORRUPTION				-302
#define WE_ERR_PROCESSING_FAILED			-303
#define WE_ERR_INSUFFICIENT_MEMORY			-304

// File operation error codes
#define WE_ERR_FILE_NOT_FOUND				-401
#define WE_ERR_FILE_ACCESS_DENIED			-402
#define WE_ERR_FILE_WRITE_ERROR				-403
#define WE_ERR_FILE_READ_ERROR				-404
#define WE_ERR_FILE_FORMAT_INVALID			-405

// Calibration error codes
#define WE_ERR_CALIBRATION_FAILED			-501
#define WE_ERR_CALIBRATION_DATA_INVALID		-502
#define WE_ERR_CALIBRATION_NOT_FOUND		-503


struct SDKError {
	SDKError(int errCode, std::string errMsg) :errCode(errCode), errMsg(errMsg) {};
	SDKError(int errCode) :errCode(errCode), errMsg("") {};
	int errCode;
	std::string errMsg;
};

// Function to return error message as string
static std::string GetErrorMessage(const SDKError& error) {
	return error.errMsg;
}

// Function to check if error code indicates success
static bool IsSuccess(const SDKError& error) {
	return error.errCode == WE_OK;
}

// Function to check if error code indicates error
static bool IsError(const SDKError& error) {
	return error.errCode != WE_OK;
}

#endif // SENSOR3D_ERROR_CODES_H
