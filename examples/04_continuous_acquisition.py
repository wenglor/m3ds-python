"""
Receive a continuous stream of frames through a callback.

Shows: free-running acquisition (internal trigger at a set frame rate), registering a frame
callback before AcquisitionStart, handing the data from the SDK's thread to the main thread with a
queue, the frame ID and the timestamp metadata chunk (ChunkId.TIMESTAMP), the sensor's frame-rate
limits, and the shutdown order: stop acquisition, then unregister.

The callback runs on the SDK's receive thread: keep it short and never block it. Its Frame is valid
only during the call, but the arrays read from it belong to Python and can be passed on.

Usage: python 04_continuous_acquisition.py <ip> [--frames 10] [--frame-rate 1.0]
"""
from __future__ import annotations

import argparse
import queue

import numpy as np

from PyM3DS import M3DS, AcquisitionEngine, ChunkId, Frame, LowLevelException, SensorRetcode, TriggerSource


def main() -> int:
    parser = argparse.ArgumentParser(description="Receive a continuous stream of frames through a callback.")
    parser.add_argument("ip", help="IP address of the sensor")
    parser.add_argument("--frames", type=int, default=10, help="number of frames to receive")
    parser.add_argument("--frame-rate", type=float, default=1.0,
                        help="frames per second, within the range the example prints")
    args = parser.parse_args()

    received = queue.Queue(maxsize=4)
    dropped_count = 0

    def on_frame(frame: Frame) -> None:
        nonlocal dropped_count
        try:
            # Acquisition timestamp in nanoseconds, 8 bytes little-endian.
            timestamp_ns = int.from_bytes(frame.get_chunk_by_id(ChunkId.TIMESTAMP)[:8], "little")
        except LowLevelException as error:
            if error.return_code != SensorRetcode.DATA_NOT_AVAILABLE:
                raise
            timestamp_ns = None  # this frame carries no timestamp chunk
        try:
            received.put_nowait((frame.get_id(), timestamp_ns, frame.get_range()))
        except queue.Full:
            dropped_count += 1  # the main thread is too slow: drop rather than block the SDK thread

    with M3DS(args.ip) as sensor:
        sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
        sensor.SetTriggerSource(TriggerSource.INTERNAL)
        # The valid frame rate depends on the current settings, so read it after setting them.
        print(f"AcquisitionFrameRate range: "
              f"{sensor.GetAcquisitionFrameRateMin()} to {sensor.GetAcquisitionFrameRateMax()} fps")
        sensor.SetAcquisitionFrameRate(args.frame_rate)

        # Register before starting, so no frame is delivered without a receiver.
        sensor.register_frame_callback(on_frame)
        sensor.SetAcquisitionStart()
        try:
            previous_timestamp_ns = None
            for count in range(1, args.frames + 1):
                try:
                    frame_id, timestamp_ns, points = received.get(timeout=10 / args.frame_rate)
                except queue.Empty:
                    print("No frame arrived in time. Check the frame rate and the trigger source.")
                    return 1
                interval = ""
                if timestamp_ns is None:
                    interval = ", no timestamp"
                elif previous_timestamp_ns is not None:
                    interval = f", {(timestamp_ns - previous_timestamp_ns) / 1e6:.0f} ms after the previous one"
                previous_timestamp_ns = timestamp_ns
                print(f"Frame {count}: id {frame_id}, {np.count_nonzero(points[:, 2])} valid points{interval}")
        finally:
            sensor.SetAcquisitionStop()
            sensor.unregister_frame_callback()

    if dropped_count:
        print(f"{dropped_count} frame(s) were dropped because the queue was full.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
