/***************************************************************************
 * defines.h
 ***************************************************************************
 *
 * Project:      Sensor3D SDK
 * Author(s):    Julia Bichler
 * Description:  Public SDK type/handle definitions, component and chunk
 *               IDs, and coordinate/transformation structs used by the
 *               public API
 *
 * (c) 2026 by wenglor MEL GmbH
 *
 ***************************************************************************/

#ifndef SENSOR3D_DEFINES_H
#define SENSOR3D_DEFINES_H

#include <stdint.h>
#include <string.h>

typedef struct SensorHandle_t* SensorHandle;

typedef struct FrameHandle_t* FrameHandle;

typedef void (*FrameCallback)(FrameHandle handle, void* userdata);

// Sensor status
#define SENSOR_DISCONNECTED  0x0
#define SENSOR_CONNECTED  0x1

//Component types
#define POINTCLOUD_ABC32F 0x026000C0
#define CONFIDENCE_8	0x010800C6
#define INTENSITY_MONO12 0x01100005

//Chunk Types
#define CHUNK_TIMESTAMP 	0x4E545054
#define CHUNK_CRC32 		0x43523332
#define CHUNK_OVERTRIGGER 	0x4F565452

// Maximum length of ComponentInfo::format_name, including the terminating null
#define SENSOR3D_FORMAT_NAME_LEN 64

// Describes one data component of a frame.
//
// Retrieved either by format with Sensor3D_FrameGetComponentInfo, or by
// position with Sensor3D_FrameGetComponentInfoByIndex for an index in
// [0, Sensor3D_FrameGetNrComponents):
//
//     ComponentInfo info;
//     Sensor3D_FrameGetComponentInfo(frame, POINTCLOUD_ABC32F, &info);
//
// Every field is an output except struct_size, which the constructor already
// sets to sizeof(ComponentInfo) - do not overwrite it before the call.
//
// Either way the index field reports where the component sits, so a lookup by
// format can be followed by index-based access to the same component.
//
// On return, struct_size holds the number of bytes actually written, which is
// min(the value passed in, the size the SDK was built with). This keeps the
// struct extensible: fields may be appended in a future SDK version without
// breaking binaries compiled against an older header.
struct ComponentInfo {
    uint32_t struct_size;      // IN: sizeof(ComponentInfo). OUT: bytes written
    uint32_t index;            // component index, echoed back
    uint64_t data_size_bytes;  // exact buffer size needed to read this component
    uint64_t timestamp;        // component acquisition timestamp in nanoseconds
    int64_t  type_id;          // semantic component id: 1=Intensity, 4=Range,
                               // 6=Confidence, 0x8001=Metadata
    int32_t  format;           // pixel format code, e.g. POINTCLOUD_ABC32F
    uint32_t width;            // 2D component: pixels per row. 1D: element count
    uint32_t height;           // 2D component: number of rows. 1D: 1
    uint32_t bits_per_pixel;   // total bits per pixel across all channels
    uint32_t region_offset_x;
    uint32_t region_offset_y;
    uint32_t part_count;       // > 1 for a planar (multi-part) component
    uint16_t padding_x;        // trailing padding bytes per row
    uint16_t padding_y;        // trailing padding rows
    int16_t  group_id;
    int16_t  source_id;
    int16_t  region_id;
    uint8_t  is_chunk;         // 1 = chunk/metadata component, not image data
    uint8_t  is_valid;         // 0 = the decoder flagged this component malformed
    char     format_name[SENSOR3D_FORMAT_NAME_LEN]; // e.g. "Coord3D_ABC32f"

    // Zero-initializes every byte - including any compiler-inserted padding,
    // which a member-initializer list cannot reach - and pins struct_size to
    // this build's sizeof(ComponentInfo), so the versioning handshake
    // struct_size implements can no longer be forgotten at the call site.
    ComponentInfo() {
        memset(this, 0, sizeof(ComponentInfo));
        struct_size = sizeof(ComponentInfo);
    }
};

// Pins the v1 layout: appending fields is safe and changes sizeof, but a
// reorder/insert/removal that changes these values breaks every binary
// compiled against this header, including on the customer's own toolchain.
static_assert(sizeof(ComponentInfo) == 136, "ComponentInfo layout changed");
static_assert(alignof(ComponentInfo) == 8, "ComponentInfo alignment changed");

enum AXIS {
	X = 0,
	Y = 1,
	Z = 2
};

struct TRANSLATION {
	TRANSLATION(): x(0), y(0), z(0) {};
	TRANSLATION(float x, float y, float z) :x(x), y(y), z(z) {};
	float x;
	float y;
	float z;
};

struct ROTATION_EULER{
	ROTATION_EULER(AXIS axis1, AXIS axis2, AXIS axis3): axis_1(axis1), axis_2(axis2), axis_3(axis3), rot_1(0), rot_2(0), rot_3(0) {};
	ROTATION_EULER(AXIS axis1, AXIS axis2, AXIS axis3, float rot_1, float rot_2, float rot_3) :axis_1(axis1), axis_2(axis2), axis_3(axis3), rot_1(rot_1), rot_2(rot_2),rot_3(rot_3)  {};
	AXIS axis_1;
	float rot_1;
	AXIS axis_2;
	float rot_2;
	AXIS axis_3;
	float rot_3;
};

struct ROTATION_RODRIGUES {
	ROTATION_RODRIGUES(): x(0), y(0), z(0) {};
	ROTATION_RODRIGUES(float x, float y, float z) :x(x), y(y), z(z) {};
	float x;
	float y;
	float z;
};

struct ROTATION_QUATERNIONS {
	ROTATION_QUATERNIONS(): w(0), x(0), y(0), z(0) {};
	ROTATION_QUATERNIONS(float w, float x, float y, float z) :w(w), x(x), y(y), z(z) {};
	float w;
	float x;
	float y;
	float z;
};


struct POSE3D_EULER {
	POSE3D_EULER(AXIS axis1, AXIS axis2, AXIS axis3) : rotation(axis1, axis2, axis3) {};
	TRANSLATION translation;
	ROTATION_EULER rotation;
};

struct POSE3D_RODRIGUES{
	TRANSLATION translation;
	ROTATION_RODRIGUES rotation;
};

struct POSE3D_QUATERNIONS {
	TRANSLATION translation;
	ROTATION_QUATERNIONS rotation;
};

enum CalibrationType {
	EyeToHand,
	EyeInHand
};

// Point structs
typedef struct POINT3F{
	float x;
	float y;
	float z;
};


#define SENSOR3D_DEVICE_FIELD_LEN 64
#define SENSOR3D_DEVICE_NAME_LEN  128

// Describes one device found on the network. Follows the same struct_size
// versioning convention as ComponentInfo (see ADR 0005): the constructor
// already sets struct_size to sizeof(DeviceInfo), so declaring one and
// passing its address is enough - no separate assignment needed.
struct DeviceInfo {
	uint32_t struct_size;      // IN: sizeof(DeviceInfo). OUT: bytes written
	char serialNumber[SENSOR3D_DEVICE_FIELD_LEN];
	char articleNumber[SENSOR3D_DEVICE_FIELD_LEN];
	char mac[SENSOR3D_DEVICE_FIELD_LEN];
	char ip[SENSOR3D_DEVICE_FIELD_LEN];
	char netmask[SENSOR3D_DEVICE_FIELD_LEN];
	char gateway[SENSOR3D_DEVICE_FIELD_LEN];
	char deviceType[SENSOR3D_DEVICE_FIELD_LEN];
	char deviceState[SENSOR3D_DEVICE_FIELD_LEN];
	char firmwareVersion[SENSOR3D_DEVICE_FIELD_LEN];
	char hardwareVersion[SENSOR3D_DEVICE_FIELD_LEN];
	char userDefinedName[SENSOR3D_DEVICE_NAME_LEN];
	char connectedTo[SENSOR3D_DEVICE_FIELD_LEN];
	bool authentication;

	// Zero-initializes every byte - including the 3 bytes of compiler-inserted
	// padding after authentication, which a member-initializer list cannot
	// reach - and pins struct_size to this build's sizeof(DeviceInfo),
	// mirroring ComponentInfo's constructor.
	DeviceInfo() {
		memset(this, 0, sizeof(DeviceInfo));
		struct_size = sizeof(DeviceInfo);
	}
};

// Pins the v1 layout: appending fields is safe and changes sizeof, but a
// reorder/insert/removal that changes these values breaks every binary
// compiled against this header, including on the customer's own toolchain.
static_assert(sizeof(DeviceInfo) == 840, "DeviceInfo layout changed");
static_assert(alignof(DeviceInfo) == 4, "DeviceInfo alignment changed");


#endif