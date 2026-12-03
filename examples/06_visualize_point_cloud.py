"""
Capture one 3D point cloud and inspect it in an interactive 3D viewer.

Shows: the capture from 02, colored by intensity and displayed with Open3D. Rotate with the
mouse, zoom with the wheel, close the window to end.

Needs Open3D, which PyM3DS itself doesn't depend on:
    pip install -r requirements.txt    (or: pip install open3d)

Usage: python 06_visualize_point_cloud.py <ip> [--no-filter-invalid] [--timeout 5000]
"""
from __future__ import annotations

import argparse

import numpy as np

try:
    import open3d as o3d
except ImportError:
    raise SystemExit("This example needs Open3D: pip install -r requirements.txt (or: pip install open3d)")

from PyM3DS import M3DS, AcquisitionEngine, TriggerSource


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture one 3D point cloud and show it in a 3D viewer.")
    parser.add_argument("ip", help="IP address of the sensor")
    parser.add_argument("--filter-invalid", action=argparse.BooleanOptionalAction, default=True,
                        help="drop points without a valid measurement (z == 0)")
    parser.add_argument("--timeout", type=int, default=5000, help="time to wait for the frame, in milliseconds")
    args = parser.parse_args()

    with M3DS(args.ip) as sensor:
        sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
        sensor.SetTriggerSource(TriggerSource.SOFTWARE)
        sensor.SetAcquisitionStart()
        try:
            sensor.SetSoftwareTrigger()
            with sensor.frame(timeout=args.timeout) as frame:
                points = frame.get_range()
                intensity = frame.get_intensity()
        finally:
            sensor.SetAcquisitionStop()

    if args.filter_invalid:
        valid = points[:, 2] != 0
        points, intensity = points[valid], intensity[valid]
    if len(points) == 0:
        print("The frame has no valid points. Check the object distance, exposure and brightness.")
        return 1
    print(f"Showing {len(points)} points. Close the window to end.")

    point_cloud = o3d.geometry.PointCloud()
    point_cloud.points = o3d.utility.Vector3dVector(points.astype(np.float64))
    # Open3D expects RGB values from 0 to 1: scale the intensity to a gray value.
    gray = intensity.astype(np.float64) / max(int(intensity.max()), 1)
    point_cloud.colors = o3d.utility.Vector3dVector(np.column_stack((gray, gray, gray)))
    o3d.visualization.draw_geometries([point_cloud], window_name="M3DS point cloud")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
