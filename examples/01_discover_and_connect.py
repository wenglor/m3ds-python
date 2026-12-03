"""
Find 3D Sensors on the network and connect to one of them.

Shows: update_device_list() / get_device_info() to discover sensors, connecting with
`with M3DS(ip) as sensor:`, the sensor's identity, and the PyM3DS and core library versions.

Usage:
    python 01_discover_and_connect.py          connects to the first sensor found
    python 01_discover_and_connect.py <ip>     connects to the sensor at <ip>
"""
from __future__ import annotations

import argparse

import PyM3DS
from PyM3DS import M3DS, SensorConnectException, dll_version, get_device_info, update_device_list


def main() -> int:
    parser = argparse.ArgumentParser(description="Find 3D Sensors on the network and connect to one.")
    parser.add_argument("ip", nargs="?", help="IP address of the sensor (default: the first sensor found)")
    args = parser.parse_args()

    print(f"PyM3DS {PyM3DS.__version__}, core library {dll_version()}")
    print(f"  loaded from {PyM3DS.library_path()}")

    device_count = update_device_list()
    devices = [get_device_info(index) for index in range(device_count)]
    print(f"\nFound {device_count} sensor(s) on the network:")
    for device in devices:
        held_by = f"  (connected to {device.connected_to})" if device.connected_to else ""
        print(f"  {device.ip:15}  {device.article_number}  serial {device.serial_number}  "
              f"firmware {device.firmware_version}  {device.device_state}{held_by}")

    ip = args.ip or (devices[0].ip if devices else None)
    if ip is None:
        print("\nNo sensor found. Pass its IP address: python 01_discover_and_connect.py <ip>")
        return 1

    print(f"\nConnecting to {ip} ...")
    try:
        # Leaving the with block disconnects, also when an exception is raised inside it.
        with M3DS(ip) as sensor:
            print(f"Connected: {sensor.is_connected()}")
            print(f"  article number    {sensor.article_number}")
            print(f"  serial number     {sensor.serial_number}")
            print(f"  firmware version  {sensor.firmware_version}")
            print(f"  hardware version  {sensor.hardware_version}")
            print(f"  MAC address       {sensor.mac}")
            print(f"  camera chip       {sensor.camera_width} x {sensor.camera_height} pixels")
            print(f"  image size        {sensor.GetWidth()} x {sensor.GetHeight()} pixels")
    except SensorConnectException:
        print(f"Could not connect to {ip}. Check the network connection and the IP address, "
              f"and that no other application is connected to the sensor.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
