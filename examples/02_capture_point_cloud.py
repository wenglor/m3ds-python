"""
Capture one 3D point cloud and save it as a PLY file.

Shows: configuring a 3D capture, a software trigger, reading one frame with
`with sensor.frame() as frame:`, and the frame's range, intensity and confidence as numpy arrays.
Open the PLY file in a point cloud viewer, e.g. CloudCompare or MeshLab.

Usage: python 02_capture_point_cloud.py <ip> [--output point_cloud.ply] [--timeout 5000]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from PyM3DS import M3DS, AcquisitionEngine, ComponentType, TriggerSource


def save_ply(path: Path, points: np.ndarray, intensity: np.ndarray) -> None:
    # Binary PLY with x, y, z and intensity, written without an extra package.
    vertices = np.empty(len(points), dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("intensity", "<u2")])
    vertices["x"], vertices["y"], vertices["z"] = points.T
    vertices["intensity"] = intensity
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        f"element vertex {len(vertices)}\n"
        "property float x\nproperty float y\nproperty float z\nproperty ushort intensity\n"
        "end_header\n"
    )
    with open(path, "wb") as ply_file:
        ply_file.write(header.encode("ascii"))
        vertices.tofile(ply_file)


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture one 3D point cloud and save it as a PLY file.")
    parser.add_argument("ip", help="IP address of the sensor")
    parser.add_argument("--output", type=Path, default=Path("point_cloud.ply"), help="PLY file to write")
    parser.add_argument("--timeout", type=int, default=5000, help="time to wait for the frame, in milliseconds")
    args = parser.parse_args()

    with M3DS(args.ip) as sensor:
        # Some settings can't be written during acquisition: configure before AcquisitionStart.
        sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
        sensor.SetTriggerSource(TriggerSource.SOFTWARE)

        sensor.SetAcquisitionStart()
        try:
            sensor.SetSoftwareTrigger()
            # The frame is released when the with block ends; the arrays read from it stay valid.
            with sensor.frame(timeout=args.timeout) as frame:
                frame_id = frame.get_id()
                points = frame.get_range()
                intensity = frame.get_intensity()
                # Which components a frame carries depends on the configuration (ComponentEnable*).
                present_types = {info.type_id for info in frame.list_components()}
                confidence = frame.get_confidence() if ComponentType.CONFIDENCE.value in present_types else None
        finally:
            sensor.SetAcquisitionStop()

    # A point without a valid measurement has z == 0.
    valid = points[:, 2] != 0
    valid_points = points[valid]
    print(f"Frame {frame_id}: {len(points)} points, {len(valid_points)} valid "
          f"({100 * len(valid_points) / len(points):.1f} %)")
    print(f"  range       {points.dtype} {points.shape}  (x, y, z per point)")
    print(f"  intensity   {intensity.dtype} {intensity.shape}")
    if confidence is not None:
        print(f"  confidence  {confidence.dtype} {confidence.shape}")
    if len(valid_points):
        print(f"  x from {valid_points[:, 0].min():.1f} to {valid_points[:, 0].max():.1f}")
        print(f"  y from {valid_points[:, 1].min():.1f} to {valid_points[:, 1].max():.1f}")
        print(f"  z from {valid_points[:, 2].min():.1f} to {valid_points[:, 2].max():.1f}")

    save_ply(args.output, valid_points, intensity[valid])
    print(f"Saved the valid points to {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
