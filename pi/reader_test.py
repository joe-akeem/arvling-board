#!/usr/bin/env python3
"""First test of the NFC readers (PN532 V3 over I2C) on a Raspberry Pi.

Without options the test reads one reader wired directly to the Pi. With
--channels it reads readers behind the I2C multiplexer (TCA9548A), in turn.
Prints every UID the way Arvling shows it (04:A2:3F:...).

    python reader_test.py
    python reader_test.py --channels 0
    python reader_test.py --channels 0,1,2,3,4

Part of the Arvling build guide: https://github.com/joe-akeem/arvling-board
"""

import argparse
import time

import board
import busio
from adafruit_pn532.i2c import PN532_I2C


def uid_text(uid: bytes) -> str:
    return ":".join(f"{b:02X}" for b in uid)


def start_reader(bus, name: str) -> PN532_I2C:
    pn = PN532_I2C(bus)
    _, version, revision, _ = pn.firmware_version
    pn.SAM_configuration()
    print(f"{name}: found PN532, firmware {version}.{revision}")
    return pn


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--channels", help="multiplexer channels, e.g. 0,1,2")
    parser.add_argument("--wait", type=float, default=0.2,
                        help="seconds each reader waits for a tag")
    args = parser.parse_args()

    i2c = busio.I2C(board.SCL, board.SDA)
    readers: dict[str, PN532_I2C] = {}
    if args.channels:
        import adafruit_tca9548a

        mux = adafruit_tca9548a.TCA9548A(i2c)
        for ch in (int(c) for c in args.channels.split(",")):
            name = f"Channel {ch}"
            try:
                readers[name] = start_reader(mux[ch], name)
            except (RuntimeError, OSError, ValueError) as e:
                print(f"{name}: no reader ({e})")
    else:
        readers["Reader"] = start_reader(i2c, "Reader")
    if not readers:
        raise SystemExit("No reader found.")

    print("Place a tag on the reader (Ctrl+C to quit) ...")
    present: dict[str, str | None] = dict.fromkeys(readers)
    while True:
        for name, pn in readers.items():
            start = time.monotonic()
            try:
                uid = pn.read_passive_target(timeout=args.wait)
            except RuntimeError as e:
                print(f"{name}: read error ({e})")
                continue
            now = uid_text(uid) if uid else None
            if now != present[name]:
                if now:
                    ms = (time.monotonic() - start) * 1000
                    print(f"{name}: placed {now} ({ms:.0f} ms)")
                else:
                    print(f"{name}: removed {present[name]}")
                present[name] = now


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
