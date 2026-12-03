"""
Read and write sensor settings, and see their effect on the captured data.

Shows: the typed Get*/Set* methods with enums, a setting's valid range (Min/Max), which depends on
the mode, and that some settings can't be written during acquisition. Features without a typed
method are reached by name, see 05.

Usage: python 03_configure_settings.py <ip> [--brightness 20 60 100] [--timeout 5000]
"""
from __future__ import annotations

import argparse

import numpy as np

from PyM3DS import M3DS, AcquisitionEngine, Engine3D, TriggerSource


def main() -> int:
    parser = argparse.ArgumentParser(description="Read and write sensor settings and see their effect.")
    parser.add_argument("ip", help="IP address of the sensor")
    parser.add_argument("--brightness", type=int, nargs="+", default=[20, 60, 100],
                        help="LightBrightness values (0-100 %%) to capture with")
    parser.add_argument("--timeout", type=int, default=5000, help="time to wait for each frame, in milliseconds")
    args = parser.parse_args()

    with M3DS(args.ip) as sensor:
        # Typed access: the method names are the SDK's feature names, the values are enums or numbers.
        print("Current settings:")
        print(f"  AcquisitionEngine  {sensor.GetAcquisitionEngine().name}")
        print(f"  TriggerSource      {sensor.GetTriggerSource().name}")
        print(f"  ExposureTime       {sensor.GetExposureTime()} us")
        print(f"  LightBrightness    {sensor.GetLightBrightness()} %")

        # Stop-mode settings: write them before AcquisitionStart (or after AcquisitionStop).
        sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
        sensor.SetEngine3D(Engine3D.PHASE)
        sensor.SetTriggerSource(TriggerSource.SOFTWARE)
        # The valid exposure range depends on the 3D engine, so read it after setting the engine.
        print(f"\nExposureTime range for the phase engine: "
              f"{sensor.GetExposureTimeMin()} to {sensor.GetExposureTimeMax()} us")
        sensor.SetExposureTime(15000)
        print(f"ExposureTime set to {sensor.GetExposureTime()} us")

        # LightBrightness can be changed while acquiring: capture one frame per value.
        print("\nEffect of LightBrightness on the captured data:")
        sensor.SetAcquisitionStart()
        try:
            for brightness in args.brightness:
                sensor.SetLightBrightness(brightness)
                sensor.SetSoftwareTrigger()
                with sensor.frame(timeout=args.timeout) as frame:
                    points = frame.get_range()
                    intensity = frame.get_intensity()
                valid_share = 100 * np.count_nonzero(points[:, 2]) / len(points)
                print(f"  {brightness:3} %: mean intensity {intensity.mean():7.1f}, valid points {valid_share:5.1f} %")
        finally:
            sensor.SetAcquisitionStop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
