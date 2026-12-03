# PyM3DS examples

Runnable examples for PyM3DS, the Python wrapper of the wenglor 3D Sensor (M3DS) SDK. Work through
01 to 05 in order: each one adds one concept to the previous ones. 06 and 07 are optional extras.

| # | Example | What you learn |
|---|---|---|
| 01 | [`01_discover_and_connect.py`](01_discover_and_connect.py) | Find sensors on the network, connect, read the sensor's identity and the library versions. |
| 02 | [`02_capture_point_cloud.py`](02_capture_point_cloud.py) | Capture one point cloud and save it as a PLY file. |
| 03 | [`03_configure_settings.py`](03_configure_settings.py) | Read and write settings, and see their effect on the data. |
| 04 | [`04_continuous_acquisition.py`](04_continuous_acquisition.py) | Receive a continuous frame stream through a callback. |
| 05 | [`05_error_handling.py`](05_error_handling.py) | Recognise SDK errors and leave the sensor ready for the next run. |
| 06 | [`06_visualize_point_cloud.py`](06_visualize_point_cloud.py) | Inspect a point cloud in an interactive 3D viewer (Open3D). |
| 07 | [`07_live_view.py`](07_live_view.py) | Show the 2D camera image live (OpenCV). |

## Requirements
- Python 3.10 or newer, with PyM3DS installed (`pip install PyM3DS`). Examples 01 to 05 need nothing
  else.
- For 06 and 07: `pip install -r requirements.txt`.
- A 3D Sensor reachable over the network. Every example takes its IP address as the first argument;
  01 also finds it for you.

## Running
```
python 01_discover_and_connect.py
python 02_capture_point_cloud.py <sensor-ip>
python 02_capture_point_cloud.py --help
```

The examples change the sensor's current settings (acquisition mode, trigger source, exposure, ...).
They don't save them to a user set.
