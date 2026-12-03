# PyM3DS - An M3DS Python Library

**Documentation:** [PyM3DS API reference](https://wenglor.github.io/m3ds-python/)

## Introduction
PyM3DS is a python wrapper library, which makes it easy to interact with wenglor M3DS sensors. It contains wrapper functions for the M3DS SDK 
(Sensor3d.dll), i.e., it uses the PyM3DS SDK (Sensor3d.dll) internally but makes python programmer's life easy when working with M3DS. 

## System requirements

- [Python >= 3.10, < 4.0](https://www.python.org/downloads/)
- Supported platforms: **Windows (x86-64)** and **Linux (x86-64, glibc >= 2.31, i.e. Ubuntu 20.04 LTS or newer; the wheel is tagged `manylinux_2_31_x86_64`)**, each with a **64-bit Python**. The M3DS core library is bundled in the wheel for these platforms; a 32-bit Python, ARM or macOS gets a clear error naming the detected platform.

## Installation

### From a wheel

PyM3DS is published on its GitHub releases page as one wheel per supported platform, each bundling the M3DS core
library for that platform: `py3-none-win_amd64` (Windows 64-bit) and `py3-none-manylinux_2_31_x86_64` (Linux x86-64).
Download the wheel for your platform and install it with pip:

```
>> pip install pym3ds-<version>-py3-none-<platform>.whl
```

pip installs the dependencies (NumPy, packaging) automatically.

### From source (internal development)

Clone the repository and install it in editable mode. The install runs a build step that generates the
typed command mixin (`PyM3DS/m3ds/_generated/commands.py`) from the command table.

```
>> git clone <repository-url> PyM3DS
>> cd PyM3DS
>> pip install -e .
```

or, with Poetry:

```
>> poetry install
```

The source repository contains no M3DS core library; only the released wheels bundle one. Point the
`M3DS_LIBRARY_PATH` environment variable at the full path of a `Sensor3d.dll` (Windows) or
`libSensor3D.so` (Linux) before importing PyM3DS, otherwise `import PyM3DS` fails.

The optional examples 06 and 07 under [`examples/`](examples/) need extra packages (Open3D, OpenCV)
that PyM3DS itself does not depend on. Install them only if you want to run those two:

```
>> pip install -r examples/requirements.txt
```

### Running the tests

The suite under [`tests/`](tests/) contains **offline unit tests of the PyM3DS API** — they exercise the wrapper's own logic (connection handling, command encoding and decoding, frame lifetime, enums and library loading) with the M3DS SDK faked, so they run **without a real sensor connected**. They are deliberately *not* hardware or integration tests; end-to-end verification against a physical sensor is maintained in a separate suite.

With the development dependencies installed (via `poetry install`), run them from the repository root:

```
>> pytest
```

The run also reports code coverage for the `PyM3DS` package. Coverage is around 85%, not 100%, because the remaining paths run only against real hardware (mainly the frame reads in `_data_reader`).

## Usage

### First things first

***Note***

*The M3DS core library (`Sensor3d.dll` on Windows, `libSensor3D.so` on Linux) is **bundled inside the PyM3DS package** and loaded automatically — you no longer need to create a `lib/` folder or copy the library into your project. It ships at `PyM3DS/m3ds/lib/vendor/<platform>/` and is resolved relative to the installed package, so PyM3DS works from any working directory.*

*On Linux, the wheel bundles `libSensor3D.so` and the system libraries it needs in the same way.*

The bundled library is **always preferred**. If no library is bundled (a source checkout, or an unsupported platform), PyM3DS falls back to the path in the `M3DS_LIBRARY_PATH` environment variable; if neither is available it raises a clear error naming the current platform and the supported ones. You can check which library was actually loaded:

```pycon
>> import PyM3DS
>> PyM3DS.library_path()
'.../PyM3DS/m3ds/lib/vendor/win_amd64/Sensor3d.dll'
```

### Creating the sensor object

Creating the sensor object requires only IPAddress (string). Upon instantiation a log line will also be printed with the package name and its version.

```
>> from PyM3DS import M3DS

>> sensor = M3DS("192.0.2.50")
[2025.11.24 10:13:30.093][ INFO] Sensor object with IP address 192.0.2.50 has been instantiated | Package: PyM3DS | Version: 1.0.0

>> sensor         # repr() shows the IP, connection state and cached identity (all empty until connected)
M3DS(ip='192.0.2.50', connected=False, article_number='', serial_number='', firmware_version='', hardware_version='', mac='')
```

### Connecting to the sensor

The `connect()` function has to be called in order to establish the Ethernet connection with the sensor over TCP and via M3DS SDK. 

```
>> import logging
>> logging.basicConfig(level=logging.INFO)
>> sensor.connect()
[2025.11.24 10:13:40.583][ INFO] Sensor successfully connected -> M3DS(ip='192.0.2.50', connected=True, article_number='M3DS113', serial_number='001069', firmware_version='1.0.0', hardware_version='1.0.1', mac='54:4A:05:0A:53:90')

>> print(sensor)
M3DS(ip='192.0.2.50', connected=True, article_number='M3DS113', serial_number='001069', firmware_version='1.0.0', hardware_version='1.0.1', mac='54:4A:05:0A:53:90')
```

At `logging.DEBUG` level, `connect()` additionally logs each underlying `GetDevice*` / `GetSensor*` read it issues to populate the cached values below.

On a successful connection, PyM3DS caches the sensor's identity and camera geometry on the `sensor` object (read once at connect; accessing them afterwards makes no SDK call):

- `article_number`, `serial_number`, `producer`, `hardware_version`, `firmware_version`, `hardware_id`, `mac`
- `camera_width`, `camera_height`

If any of these reads fails, `connect()` closes the connection again and re-raises the original exception, so a failed `connect()` never leaves the sensor connected.

```pycon
>> sensor.article_number
'M3DS113'

>> sensor.producer
'wenglor sensoric GmbH'

>> sensor.camera_width, sensor.camera_height
(2448, 2048)
```

`sensor.info` returns the cached identity together with the live connection state as a dict (no SDK call):

```pycon
>> sensor.info
{'ip': '192.0.2.50', 'connected': True, 'article_number': 'M3DS113', 'serial_number': '001069', 'firmware_version': '1.0.0', 'hardware_version': '1.0.1', 'mac': '54:4A:05:0A:53:90'}
```

### Connection status and disconnecting

Check the connection at any time. Both calls are side-effect-free — they report state and never change the connection:

```pycon
>> sensor.is_connected()
True

>> from PyM3DS import SensorStatus
>> sensor.get_sensor_status()
<SensorStatus.CONNECTED: 1>
```

`is_connected()` returns a `bool`; `get_sensor_status()` returns a `SensorStatus` (an `IntFlag` with `CONNECTED` / `DISCONNECTED`). The core may set additional status bits, so test it with `status & SensorStatus.CONNECTED` rather than `==`.

Close the connection with `disconnect()`. It is idempotent — calling it when the sensor is not connected is a no-op.

```pycon
>> sensor.disconnect()
```

### Sending commands to the sensor

All the commands supported by the sensor (documented in the `Interface_Protocol_SDK_M3DS_EN.pdf`) are defined in the command table `PyM3DS/m3ds/_commands.py` (`sensor_commands`). At build/install time these are code-generated into a typed mixin (`PyM3DS/m3ds/_generated/commands.py`) that the `M3DS` class inherits, so every command is available as a fully typed method on the `sensor` object with IDE autocompletion. So, sending the SDK commands is like a function call on the `sensor` object as shown below. 

There are two ways to send commands to the sensor:
- Low-level `read_data()` / `write_data()` calls using raw ASCII command names and values
- Pythonic, fully typed method calls on the `sensor` object

#### Low-level `read_data()` / `write_data()`
These mirror the M3DS SDK's raw ReadData/WriteData interface:

- `sensor.write_data(command)` sends a Write Data command — the full `"Name=value"` ASCII string — and returns a `SensorRetcode` (and raises on an SDK error).
- `sensor.read_data(command)` sends a Read Data command and returns the raw response `bytes` (and raises on an SDK error).

```
>> sensor.write_data("SetExposureTime=20000")
[2025.11.24 10:22:15.985][DEBUG] Sensor WriteData b'SetExposureTime=20000'; Status -> SensorRetcode.OK
<SensorRetcode.OK: 0>

>> sensor.write_data("SetAcquisitionEngine=1")
[2025.11.24 10:22:39.290][DEBUG] Sensor WriteData b'SetAcquisitionEngine=1'; Status -> SensorRetcode.OK
<SensorRetcode.OK: 0>

>> sensor.read_data("GetExposureTime")
[2025.11.24 10:24:24.906][DEBUG] Sensor ReadData b'GetExposureTime' -> b'20000'
b'20000'

>> sensor.read_data("GetAcquisitionEngine")
[2025.11.24 10:24:39.275][DEBUG] Sensor ReadData b'GetAcquisitionEngine' -> b'1'
b'1'
```

#### Pythonic style
With this style, all the commands are executed as function calls, with and without arguments as supported by the individual sensor commands, as described below.

##### Read Data Commands

Read Data commands are executed as function calls on the sensor object as shown in the example below. Upon successful execution of the command, the value of the parameter is returned in
appropriate datatype applicable, i.e. str, int, float, bool, enum etc. Please refer [Commands and their supported datatypes](#commands-and-their-supported-datatypes) section for all the commands 
and their supported datatypes.

```
>> sensor.GetDeviceModelName()
[2025.11.24 10:26:22.469][DEBUG] Sensor ReadData b'GetDeviceModelName' -> b'M3DS113'
'M3DS113'

>> sensor.GetDeviceVersion()
[2025.11.24 10:27:40.327][DEBUG] Sensor ReadData b'GetDeviceVersion' -> b'1.0.1'
'1.0.1'
```

##### Reading the value of a property (e.g. temperature characteristics) of the sensor

Reading the value of the property of the sensor is as easy as the calling a function. This calls the Sensor3D_ReadData() function of the SDK internally. 

```
>> sensor.GetTemperatureCPU()
[2025.11.24 10:29:10.217][DEBUG] Sensor ReadData b'GetTemperatureCPU' -> b'60.48'
60.48
```

##### Write Data Commands

The Write Data commands are executed in the same way as the Read Data Commands, of course with applicable values as parameters passed while calling the function. The user is responsible for taking
care of datatype supported by each command, i.e. i.e. str, int, bool, enum etc. The library takes care of converting the datatype into appropriate ascii string command followed by
command-byte-array. Upon successful execution of the command, the status of the execution is returned immediately.

```
>> sensor.SetLightBrightness(50)
[2025.11.24 10:30:23.474][DEBUG] Sensor WriteData b'SetLightBrightness=50'; Status -> SensorRetcode.OK

>> sensor.SetExposureTime(10000)
[2025.11.24 10:30:38.722][DEBUG] Sensor WriteData b'SetExposureTime=10000'; Status -> SensorRetcode.OK

>> sensor.SetAcquisitionStart()
[2025.11.24 10:35:00.673][DEBUG] Sensor WriteData b'SetAcquisitionStart'; Status -> SensorRetcode.OK
[2025.11.24 10:35:00.734][DEBUG] Sensor ReadData b'GetHeight' -> b'2048'
[2025.11.24 10:35:00.798][DEBUG] Sensor ReadData b'GetWidth' -> b'2448'

>> sensor.SetAcquisitionStop()
[2025.11.24 10:35:56.312][DEBUG] Sensor WriteData b'SetAcquisitionStop'; Status -> SensorRetcode.OK
```


###### Setting Acquisition Engine, Stack Size

For better readability of python code, the Acquisition Engine, Stack Size have been enumerated and should be used as shown below. The library takes
care of converting the function call and the enums into appropriate ascii string command followed by command-byte-array.

```
>> from PyM3DS import AcquisitionEngine, StackSize
>> sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
[2025.11.24 10:38:08.412][DEBUG] Sensor WriteData b'SetAcquisitionEngine=1'; Status -> SensorRetcode.OK

>> sensor.SetStackSize(StackSize.STACK_SIZE_23)
[2025.11.24 10:38:34.047][DEBUG] Sensor WriteData b'SetStackSize=23'; Status -> SensorRetcode.OK

```

#### Commands and their supported datatypes

This section describes a representative subset of the commands, their datatypes and permitted values supported by this python wrapper library. Converting the special datatypes, such as boolean, enum etc., to their
respective `int` or `string` and thereafter forming the ASCII command has been taken care of by the python wrapper library.

> The **authoritative, complete** command list is the generated mixin `PyM3DS/m3ds/_generated/commands.py` (source: `PyM3DS/m3ds/_commands.py`). Every `Get*`/`Set*` method there is typed, so your IDE will autocomplete and show the expected datatype.

<table>
    <thead>
         <tr>
            <th colspan=4>Read-Write Data Commands</th>
        </tr>
        <tr>
            <th>Write Data Command</th>
            <th>Read Data Command</th>
            <th>Datatype</th>
            <th>
               Permitted values that can be passed while calling <br/>
               the partial function on the `sensor` object 
            </th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td>SetAcquisitionStart</td>
            <td></td>
            <td>None</td>
            <td>None</td>
        </tr>
        <tr>
            <td>SetAcquisitionStop</td>
            <td></td>
            <td>None</td>
            <td>None</td>
        </tr>
        <tr>
            <td>SetAcquisitionFrameRate</td>
            <td>GetAcquisitionFrameRate</td>
            <td>int | float</td>
            <td>0.1 ... 4.1 [Hz]</td>
        </tr>
        <tr>
            <td>SetExtendedWorkingArea</td>
            <td>GetExtendedWorkingArea</td>
            <td>boolean</td>
            <td>
               True = Enable<br/>
               False = Disable
            </td>
        </tr>
        <tr>
            <td>SetExposureTime</td>
            <td>GetExposureTime</td>
            <td>int</td>
            <td>Positive integer values [&micro;s]</td>
        </tr>
        <tr>
            <td>SetGain</td>
            <td>GetGain</td>
            <td>int</td>
            <td>Integer value (0-100)</td>
        </tr>
        <tr>
            <td>SetEngine3D</td>
            <td>GetEngine3D</td>
            <td>enum: Engine3D</td>
            <td>
               Engine3D.STRIPE = 0<br/>
               Engine3D.PHASE = 1
            </td>
        </tr>
        <tr>
            <td>SetStackSize</td>
            <td>GetStackSize</td>
            <td>enum: StackSize</td>
            <td>
               StackSize.STACK_SIZE_14 = 14<br/>
               StackSize.STACK_SIZE_23 = 23<br/>
               StackSize.STACK_SIZE_26 = 26
            </td>
        </tr>
        <tr>
            <td>SetLightBrightness</td>
            <td>GetLightBrightness</td>
            <td>int</td>
            <td>Integer value (0-100)</td>
        </tr>
        <tr>
            <td>SetDeviceReset</td>
            <td></td>
            <td>None</td>
            <td>None</td>
        </tr>
        <tr>
            <td>SetAcquisitionEngine</td>
            <td>GetAcquisitionEngine</td>
            <td>enum: AcquisitionEngine</td>
            <td>
               AcquisitionEngine.ACQUISITION_ENGINE_2D = 0<br/>
               AcquisitionEngine.ACQUISITION_ENGINE_3D = 1
            </td>
        </tr>
        <tr>
            <td>SetAcquisitionPriority</td>
            <td>GetAcquisitionPriority</td>
            <td>enum: AcquisitionPriority</td>
            <td>
               AcquisitionPriority.INDIVIDUAL = 0<br/>
               AcquisitionPriority.ACCURATE = 1<br/>
               AcquisitionPriority.FAST = 2 (only when Engine3D = PHASE)
            </td>
        </tr>
        <tr>
            <td>SetConfidenceThreshold</td>
            <td>GetConfidenceThreshold</td>
            <td>int</td>
            <td>0 ... 255</td>
        </tr>
        <tr>
            <td>SetConfidenceFilter</td>
            <td>GetConfidenceFilter</td>
            <td>boolean</td>
            <td>True = Enable / False = Disable</td>
        </tr>
        <tr>
            <td>SetWorkingAreaCMin, SetWorkingAreaCMax</td>
            <td>GetWorkingAreaCMin, GetWorkingAreaCMax</td>
            <td>int</td>
            <td>Z (C) working-range limits</td>
        </tr>
        <tr>
            <td>SetDecimation</td>
            <td>GetDecimation</td>
            <td>enum: Decimation</td>
            <td>
               Decimation.OFF = 1<br/>
               Decimation.ON = 2<br/>
            </td>
        </tr>
        <tr>
            <td>SetProjection2D</td>
            <td>GetProjection2D</td>
            <td>enum: Projection2D</td>
            <td>
               Projection2D.SOLID = 0<br/>
               Projection2D.CROSSHAIR = 1<br/>
            </td>
        </tr>
        <tr>
            <td>SetSoftwareTrigger</td>
            <td></td>
            <td>None</td>
            <td>None</td>
        </tr>
        <tr>
            <td>SetTriggerSource</td>
            <td>GetTriggerSource</td>
            <td>enum: TriggerSource</td>
            <td>
               TriggerSource.INTERNAL = 0 (Internal)<br/>
               TriggerSource.SOFTWARE = 1 (Software)<br/>
               TriggerSource.LINE1 = 2 (Hardware Trigger via Line 1)<br/>
               TriggerSource.LINE2 = 3 (Hardware Trigger via Line 2)<br/>
               TriggerSource.LINE3 = 4 (Hardware Trigger via Line 3)<br/>
               TriggerSource.LINE4 = 5 (Hardware Trigger via Line 4)<br/>
            </td>
        </tr>
        <tr>
            <td>SetUserLED</td>
            <td>GetUserLED</td>
            <td>enum (UserLED)</td>
            <td>
               UserLED.OFF = 0 (Off)<br/>
               UserLED.GREEN = 1 (Green)<br/>
               UserLED.RED = 2 (Red)<br/>
               UserLED.ORANGE = 3 (Orange)<br/>
            </td>
        </tr>
    </tbody>
</table>

<table>
    <thead>
         <tr>
            <th colspan=3>Read-Only Data Commands</th>
        </tr>
        <tr>
            <th>Command</th>
            <th>Datatype</th>
            <th>
               Values returned in the response
            </th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td>GetDeviceFirmwareVersion</td>
            <td>str</td>
            <td>Firmware version of the sensor</td>
        </tr>
        <tr>
            <td>GetTemperatureCPU</td>
            <td>float</td>
            <td>float value</td>
        </tr>
        <tr>
            <td>GetTemperatureImageSensor</td>
            <td>float</td>
            <td>float value</td>
        </tr>
        <tr>
            <td>GetTemperatureInternalHousing</td>
            <td>float</td>
            <td>float value</td>
        </tr>
        <tr>
            <td>GetTemperatureLED</td>
            <td>float</td>
            <td>float value</td>
        </tr>
        <tr>
            <td>GetTemperatureLightEngine</td>
            <td>float</td>
            <td>float value</td>
        </tr>
        <tr>
            <td>GetDeviceModelName</td>
            <td>str</td>
            <td>Order number of the sensor</td>
        </tr>
        <tr>
            <td>GetSensorWidth</td>
            <td>int</td>
            <td>Positive integer values</td>
        </tr>
        <tr>
            <td>GetSensorHeight</td>
            <td>int</td>
            <td>Integer value</td>
        </tr>
        <tr>
            <td>GetDeviceVendorName</td>
            <td>str</td>
            <td>Name of the manufacturer</td>
        </tr>
        <tr>
            <td>GetDeviceVersion</td>
            <td>str</td>
            <td>Device Version of the sensor</td>
        </tr>
        <tr>
            <td>GetHeight</td>
            <td>int</td>
            <td>Effective height of the sensor in pixels used for pointcloud reconstruction</td>
        </tr>
        <tr>
            <td>GetWidth</td>
            <td>int</td>
            <td>Effective width of the sensor in pixels used for pointcloud reconstruction</td>
        </tr>
        <tr>
            <td>GetDeviceSerialNumber</td>
            <td>str</td>
            <td>Serial number of the sensor</td>
        </tr>
        <tr>
            <td>GetDeviceMACAddress</td>
            <td>str</td>
            <td>MAC Address of the sensor</td>
        </tr>
        <tr>
            <td>GetDeviceHwID</td>
            <td>str</td>
            <td>HwID of the sensor</td>
        </tr>
    </tbody>
</table>  


### Reading a point cloud

Open the next frame with the `sensor.frame()` context manager and read its range (XYZ) component.
The frame is released automatically when the `with` block exits.

Pre-conditions:
- Acquisition Engine set to `AcquisitionEngine.ACQUISITION_ENGINE_3D` (point-cloud mode).
- If Engine3D is `STRIPE`, Stack Size should be `StackSize.STACK_SIZE_23`.
- If Engine3D is `PHASE`, Stack Size should be `StackSize.STACK_SIZE_14` or `StackSize.STACK_SIZE_26`.

```python
from PyM3DS import AcquisitionEngine, Engine3D, StackSize, TriggerSource

sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
sensor.SetEngine3D(Engine3D.STRIPE)
sensor.SetStackSize(StackSize.STACK_SIZE_23)
sensor.SetTriggerSource(TriggerSource.SOFTWARE)
sensor.SetAcquisitionStart()
sensor.SetSoftwareTrigger()

with sensor.frame(timeout=10000) as f:
    pointcloud = f.get_range()       # float32, shape (N, 3) — XYZ per point
    intensity  = f.get_intensity()   # uint16,  shape (N,)
    confidence = f.get_confidence()  # unsigned int at the firmware's bit depth (e.g. uint8), shape (N,)

print(pointcloud.shape, intensity.shape)   # e.g. (5013504, 3) (5013504,)
```

### Inspecting and extracting individual frame components

PyM3DS exposes a frame's individual components and metadata chunks generically, so you can work
with whatever a frame carries without assuming a fixed layout. All reads go through an open `Frame`.

Open a frame and read components by semantic type or by index — both address the *same* open frame,
so by-type and by-index reads are consistent:

```python
from PyM3DS import ComponentType

with sensor.frame() as f:
    components = f.list_components()                                # -> list[ComponentInfo]
    chunks     = f.list_chunks()                                   # -> list[ChunkInfo]

    rng        = f.get_component_by_type(ComponentType.RANGE)       # float32 XYZ, shape (N, 3)
    intensity  = f.get_component_by_type(ComponentType.INTENSITY)   # uint16, shape (N,)
    confidence = f.get_component_by_type(ComponentType.CONFIDENCE)  # uint8,  shape (N,)
    comp0      = f.get_component_by_index(0)                        # read the 0th component
    info       = f.get_component_info_by_type(ComponentType.RANGE)  # ComponentInfo descriptor
    raw        = f.get_raw()                 # whole frame payload (bytes), len == f.get_size()
    frame_id   = f.get_id()                  # monotonic frame id
    chunk0     = f.get_chunk_by_index(0)     # raw bytes of the first metadata chunk
```

`ComponentType` holds the semantic ids reported in `ComponentInfo.type_id`:
`INTENSITY = 1`, `RANGE = 4`, `CONFIDENCE = 6`. Metadata is **not** a `ComponentType` — it is
delivered as a separate chunk-carrier component and is read via the chunk API
(`Frame.list_chunks()` / `Frame.get_chunk_by_index()` / `Frame.get_chunk_by_id()`).

`ChunkId` names the chunk ids: `TIMESTAMP`, `CRC32` and `OVERTRIGGER`. It is an `IntEnum`, so it
compares equal to `ChunkInfo.chunk_id`:

```python
from PyM3DS import ChunkId

with sensor.frame() as f:
    timestamp_ns = int.from_bytes(f.get_chunk_by_id(ChunkId.TIMESTAMP)[:8], "little")
    has_crc      = any(c.chunk_id == ChunkId.CRC32 for c in f.list_chunks())
```

Each documented component type also has its own accessor: `f.get_range()`, `f.get_intensity()` and
`f.get_confidence()` are the same reads as `get_component_by_type()` with `RANGE`, `INTENSITY` and
`CONFIDENCE`, and take the same `reuse_array=` argument. They raise `ComponentNotFoundException` if
the frame doesn't carry that component.

### Frame callbacks (push model)

Instead of pulling frames, you can register a callback that fires once per delivered frame with
a `Frame` for that frame. The registration stays active until you unregister it; any exception
raised inside the callback is logged and never propagates into the SDK's C caller.

The callback runs on the SDK's internal receive thread, so keep it fast. The `Frame` it receives is
**released back to the SDK as soon as the callback returns** — it is valid only for the duration of
the call, so copy out any data you need (e.g. `.copy()` the arrays) and do **not** retain the `Frame`.

```python
def on_frame(frame):
    print("frame", frame.get_id(), "->", frame.get_intensity().shape)

sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
sensor.SetTriggerSource(TriggerSource.INTERNAL)   # continuous delivery
sensor.register_frame_callback(on_frame)
sensor.SetAcquisitionStart()
# ... frames are delivered on the SDK thread while acquisition runs ...
sensor.SetAcquisitionStop()
sensor.unregister_frame_callback()
```

A complete, runnable example is in [`examples/04_continuous_acquisition.py`](examples/04_continuous_acquisition.py).

### Exceptions

The wrapper raises the following exceptions (all subclasses of `SensorException`):

1. **SensorConnectException** — connecting to the sensor failed (wrong IP address, sensor not powered up, etc.).
2. **AlreadyConnectedException** — `connect()` was called while the sensor is already connected.
3. **NotConnectedException** — a command was issued on a sensor that is not connected.
4. **AcquisitionNotStartedException** — a frame was requested while acquisition was not started.
5. **InvalidCommandTypeException** — an invalid command type was passed to `read_data()` / `write_data()`.
6. **ComponentNotFoundException** — the requested component type is not present in the frame.
7. **FrameReleasedException** — a `Frame` was accessed after it had been released.
8. **NoDevicesFoundException** — no devices were found on the network.
9. **LowLevelException** — the SDK returned a non-OK error code. The message carries both the error-code name and its numeric value, so a command the sensor does not recognize raises:

```
>> sensor.read_data("InvalidCommand")
Traceback (most recent call last):
  ...
PyM3DS.m3ds._sdk.LowLevelException: Sensor responded with error code: SensorRetcode.FEATURE_NOT_FOUND (-105)
```

The code itself is available as `e.return_code` (a `SensorRetcode`) in `except LowLevelException as e:`.

## Special Functions

### Reading the PyM3DS version

To read the installed PyM3DS wrapper version (distinct from the SDK/DLL version), use `get_version()` or the `__version__` attribute. Both are instance-free (no sensor connection needed) and return `'Unknown'` when the package metadata cannot be resolved (e.g. running from an uninstalled source tree).

```pycon
>> import PyM3DS

>> PyM3DS.__version__
'1.0.0'

>> PyM3DS.get_version()
'1.0.0'
```

## SDK Utilities

### Reading DLL Version

The DLL Version could be retrieved as shown below.

```pycon
>> from PyM3DS import dll_version

>> dll_version()
1.0.0
```

### Update Device List

To see how many M3DS devices are present in the local network, `update_device_list()` function could be called. It returns the count of devices alive in the local network.
```pycon
>> from PyM3DS import update_device_list

>> update_device_list()
5
```

### Get Device Info

This function is used to retrieve the information of intended device, the index of which is to be passed. It could be used as mentioned below

Note: The index starts at 0 and `update_device_list()` has to be called before calling the `get_device_info()` function.

```pycon
>> from PyM3DS import update_device_list, get_device_info

>> update_device_list()
5

>> get_device_info(3)   # Here the intended device is at index 3 from update_device_list()
SensorInfo(serial_number='001069', article_number='M3DS113', mac='54:4A:05:0A:53:90', ip='192.0.2.60', netmask='255.255.255.0', gateway='192.0.2.50', device_type='3D Sensor', device_state='ACTIVE', firmware_version='1.0.0', hardware_version='1.0.1', user_defined_name='3D Sensor', connected_to='', authentication=False)

```

## Example Programs

Complete, runnable example programs live in [`examples/`](examples/) (see its
[README](examples/README.md)). Work through 01 to 05 in order; each one adds one concept. 06 and 07
are optional extras that need Open3D or OpenCV, which are not PyM3DS dependencies — install them
with `pip install -r examples/requirements.txt`. Every example takes the sensor's IP address as the
first argument (01 also finds it for you); `--help` lists the options.

| # | Example | What you learn | Run |
|---|---|---|---|
| 01 | [`01_discover_and_connect.py`](examples/01_discover_and_connect.py) | Find sensors on the network, connect, read the sensor's identity and the library versions. | `python examples/01_discover_and_connect.py` |
| 02 | [`02_capture_point_cloud.py`](examples/02_capture_point_cloud.py) | Capture one point cloud and save it as a PLY file. | `python examples/02_capture_point_cloud.py <ip>` |
| 03 | [`03_configure_settings.py`](examples/03_configure_settings.py) | Read and write settings, and see their effect on the data. | `python examples/03_configure_settings.py <ip>` |
| 04 | [`04_continuous_acquisition.py`](examples/04_continuous_acquisition.py) | Receive a continuous frame stream through a callback. | `python examples/04_continuous_acquisition.py <ip>` |
| 05 | [`05_error_handling.py`](examples/05_error_handling.py) | Recognise SDK errors and leave the sensor ready for the next run. | `python examples/05_error_handling.py <ip>` |
| 06 | [`06_visualize_point_cloud.py`](examples/06_visualize_point_cloud.py) | Inspect a point cloud in an interactive 3D viewer (Open3D). | `python examples/06_visualize_point_cloud.py <ip>` |
| 07 | [`07_live_view.py`](examples/07_live_view.py) | Show the 2D camera image live (OpenCV). | `python examples/07_live_view.py <ip>` |

The examples change the sensor's current settings (acquisition mode, trigger source, exposure, ...)
but don't save them to a user set.
