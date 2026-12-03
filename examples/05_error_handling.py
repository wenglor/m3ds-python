"""
Recognise the errors the SDK reports, and leave the sensor ready for the next run.

Shows: an SDK error arrives as LowLevelException, with the code in error.return_code (a
SensorRetcode). The example provokes: unknown feature, value out of range, read-only feature,
stop-mode setting written while acquiring, frame timeout, a Frame used after its with block, and a
failed connection. `with` and `finally` handle the cleanup.

Usage: python 05_error_handling.py <ip> [--unreachable-ip 192.0.2.1] [--timeout 5000]
"""
from __future__ import annotations

import argparse
from typing import Callable

from PyM3DS import (M3DS, AcquisitionEngine, LowLevelException, SensorConnectException, SensorException,
                    SensorRetcode, TriggerSource)

HINTS = {
    SensorRetcode.FEATURE_NOT_FOUND: "unknown feature name",
    SensorRetcode.ARGUMENT_OUT_OF_RANGE: "value outside the valid range",
    SensorRetcode.ARGUMENT_INVALID: "malformed value",
    SensorRetcode.FEATURE_NOT_WRITEABLE: "the feature is read-only",
    SensorRetcode.FEATURE_NOT_READABLE: "the feature is write-only, e.g. a command",
    SensorRetcode.DEVICE_BUSY: "not possible while acquiring: stop acquisition first",
    SensorRetcode.FEATURE_NOT_AVAILABLE: "not available in the current mode or state",
    # A frame wait that runs out returns DATA_NOT_AVAILABLE (the SDK docs say TIMEOUT; checked on SDK 1.0.0).
    SensorRetcode.DATA_NOT_AVAILABLE: "no frame arrived in time: check the trigger and the timeout",
    SensorRetcode.TIMEOUT: "nothing arrived in time: check the trigger and the timeout",
}


def attempt(description: str, action: Callable[[], object]) -> None:
    try:
        result = action()
        print(f"  {description}: OK" + (f" -> {result!r}" if result is not None else ""))
    except LowLevelException as error:
        hint = HINTS.get(error.return_code, "see the SDK's error code reference")
        print(f"  {description}: {error.return_code.name} ({error.return_code.value}), {hint}")
    except SensorException as error:
        print(f"  {description}: {type(error).__name__}, {error}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Recognise and handle the errors the SDK reports.")
    parser.add_argument("ip", help="IP address of the sensor")
    parser.add_argument("--unreachable-ip", default="192.0.2.1",
                        help="an address without a sensor, for the failed connection (default: a documentation address)")
    parser.add_argument("--timeout", type=int, default=5000, help="time to wait for a triggered frame, in milliseconds")
    args = parser.parse_args()

    print("Connection:")
    try:
        M3DS(args.unreachable_ip).connect(timeout=1000)
    except SensorConnectException as error:
        print(f"  Connect to {args.unreachable_ip}: {type(error).__name__}, {error}")

    with M3DS(args.ip) as sensor:
        print("Settings:")
        # Raw access by feature name reaches what the typed methods can't express: an unknown
        # feature, a value outside the Decimation enum, a write to a feature that has no setter.
        attempt("Read 'ThisFeatureDoesNotExist'", lambda: sensor.read_data("ThisFeatureDoesNotExist"))
        attempt("Write 'Decimation=7' (only 1 and 2 are valid)", lambda: sensor.write_data("Decimation=7"))
        attempt("Write 'Width=100' (Width is read-only)", lambda: sensor.write_data("Width=100"))
        attempt("GetWidth()", sensor.GetWidth)

        sensor.SetAcquisitionEngine(AcquisitionEngine.ACQUISITION_ENGINE_3D)
        sensor.SetTriggerSource(TriggerSource.SOFTWARE)

        print("While acquiring:")
        sensor.SetAcquisitionStart()
        # finally stops acquisition even if an unexpected error ends the example, so the next run
        # doesn't find the sensor still acquiring.
        try:
            attempt("Write ExposureTime (a stop-mode setting)", lambda: sensor.SetExposureTime(15000))

            def wait_for_frame(timeout_ms: int) -> int:
                with sensor.frame(timeout=timeout_ms) as frame:
                    return frame.get_id()

            attempt("Wait 500 ms for a frame without a trigger", lambda: wait_for_frame(500))
            sensor.SetSoftwareTrigger()
            attempt("Trigger, then wait for the frame", lambda: wait_for_frame(args.timeout))

            sensor.SetSoftwareTrigger()
            with sensor.frame(timeout=args.timeout) as kept_frame:
                pass
            attempt("Read a frame after its with block", kept_frame.get_range)
        finally:
            sensor.SetAcquisitionStop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
