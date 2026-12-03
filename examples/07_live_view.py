"""
Show the sensor's 2D camera image live.

Shows: 2D mode, a trigger-and-read loop where the frame timeout does the waiting (no fixed sleep),
and turning the intensity component into an image. Press q or close the window to end.

Needs OpenCV for the window, which PyM3DS itself doesn't depend on:
    pip install -r requirements.txt    (or: pip install opencv-python)
--headless reads the images without a window and needs no OpenCV.

Usage: python 07_live_view.py <ip> [--max-frames 0] [--headless] [--timeout 2000]
"""
from __future__ import annotations

import argparse
import time

import numpy as np

from PyM3DS import M3DS, AcquisitionEngine, ComponentType, TriggerSource

WINDOW = "M3DS live view"


def main() -> int:
    parser = argparse.ArgumentParser(description="Show the sensor's 2D camera image live.")
    parser.add_argument("ip", help="IP address of the sensor")
    parser.add_argument("--max-frames", type=int, default=0, help="stop after this many images (0: until q is pressed)")
    parser.add_argument("--headless", action="store_true", help="read the images without opening a window")
    parser.add_argument("--timeout", type=int, default=2000, help="time to wait for each image, in milliseconds")
    args = parser.parse_args()

    cv2 = None
    if not args.headless:
        try:
            import cv2
        except ImportError:
            raise SystemExit("The window needs OpenCV: pip install -r requirements.txt (or: pip install opencv-python). "
                             "Or run with --headless.")
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)

    image_count = 0
    start_time = time.perf_counter()
    try:
        with M3DS(args.ip) as sensor:
            # In 2D mode only the internal and the software trigger are available.
            sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_2D)
            sensor.SetTriggerSource(TriggerSource.SOFTWARE)
            sensor.SetAcquisitionStart()
            try:
                while not args.max_frames or image_count < args.max_frames:
                    sensor.SetSoftwareTrigger()
                    with sensor.frame(timeout=args.timeout) as frame:
                        info = frame.get_component_info_by_type(ComponentType.INTENSITY)
                        image = frame.get_intensity().reshape((info.height, info.width))
                    image_count += 1

                    if cv2 is None:
                        print(f"Image {image_count}: {image.shape[1]} x {image.shape[0]}, mean {image.mean():.0f}")
                        continue
                    # Stretch the intensity to 8 bit for display.
                    cv2.imshow(WINDOW, cv2.normalize(image, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8))
                    quit_pressed = cv2.waitKey(1) & 0xFF == ord("q")
                    if quit_pressed or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                        break
            finally:
                sensor.SetAcquisitionStop()
    finally:
        if cv2 is not None:
            cv2.destroyAllWindows()

    elapsed = time.perf_counter() - start_time
    print(f"{image_count} image(s) in {elapsed:.1f} s ({image_count / elapsed:.1f} per second)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
