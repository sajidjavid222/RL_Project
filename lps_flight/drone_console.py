#!/usr/bin/env python3
"""Read a Crazyflie's console over the radio without disturbing it, and report how many times it started up
and what its power-on self-test said.

For when fly_lps.py hangs at 'connecting ...'. Stop that script (Ctrl-C) and close cfclient, switch the drone
on with a short tap, wait about 10 s, then:

    ~/crazyflie/cfclient_venv/bin/python3 drone_console.py

It polls slowly, with packets addressed to a CRTP port that has no handler: the firmware drops them on arrival
instead of queueing them, so a busy firmware's receive queues cannot fill up and trip its safety check (the
idle packets of a normal connection can, and the drone then restarts). Each poll lets the drone send one
packet back, so its queued console text comes out a packet at a time: the boot log with the power-on
self-test result ('Self test passed!' or '... [FAIL]' lines) and any assert, watchdog or stack-overflow
message. At the end it sends three echo requests to check that the main processor answers.
"""
from __future__ import annotations

import argparse
import re
import sys
import time

try:
    from cflib.drivers.crazyradio import Crazyradio
except ImportError:
    sys.exit("cflib not found - run this with the cfclient venv: ~/crazyflie/cfclient_venv/bin/python3 drone_console.py")

UNUSED_PORT = 11  # no handler or queue in the firmware (crtp.h): polls on it are dropped on arrival
CONSOLE_PORT, LINK_PORT, ECHO_CHANNEL, NULL_CHANNEL = 0, 15, 0, 3
SAFELINK_ON = (0xFF, 0x05, 0x01)
KEY_LINES = ("[FAIL]", "WARNING", "Assert", "assert", "Self test", "Stack overflow", "watchdog", "abs diff",
             "Start forced", "Free heap")


class GentleLink:
    """The raw Crazyradio with cflib's 'safelink' sequence bits, so no downlink packet is lost or duplicated."""

    def __init__(self, uri):
        m = re.fullmatch(r"radio://(\d+)/(\d+)/(250K|1M|2M)(?:/([0-9A-Fa-f]{10}))?", uri)
        if not m:
            raise ValueError(f"cannot parse {uri}")
        self.radio = Crazyradio(devid=int(m[1]))
        self.radio.set_channel(int(m[2]))
        self.radio.set_data_rate({"250K": Crazyradio.DR_250KPS, "1M": Crazyradio.DR_1MPS,
                                  "2M": Crazyradio.DR_2MPS}[m[3]])
        self.radio.set_address(bytes.fromhex(m[4] or "E7E7E7E7E7"))
        self.radio.set_arc(3)
        self.up = self.down = 0
        self.safelink = False
        for _ in range(10):  # same handshake as cflib's radio driver
            ack = self.radio.send_packet(SAFELINK_ON)
            if ack and ack.ack and ack.data and tuple(ack.data) == SAFELINK_ON:
                self.safelink = True
                break

    def send(self, packet):
        """-> (acknowledged, new downlink packet as bytes (header + data) or None)."""
        packet = bytearray(packet)
        if self.safelink:
            packet[0] = (packet[0] & 0xF3) | self.up << 3 | self.down << 2
        ack = self.radio.send_packet(packet)
        if not (ack and ack.ack):
            return False, None
        data = bytes(ack.data) if ack.data else b""
        fresh = None
        if data and (not self.safelink or (data[0] & 0x04) == (self.down << 2)):
            fresh = data
            if self.safelink:
                self.down ^= 1
        if self.safelink:
            self.up ^= 1
        return True, fresh

    def close(self):
        self.radio.close()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--uri", default="radio://0/80/2M/E7E7E7E7E7")
    p.add_argument("--seconds", type=float, default=20.0, help="how long to read (default 20)")
    p.add_argument("--poll-ms", type=float, default=50.0, help="time between polls (default 50 ms)")
    args = p.parse_args()

    try:
        link = GentleLink(args.uri)
    except Exception as e:  # noqa: BLE001 - e.g. the Crazyradio is held by another program
        sys.exit(f"cannot open the Crazyradio ({e}): is cfclient or another script still using it?")

    print(f"reading {args.uri} for {args.seconds:.0f} s, one poll every {args.poll_ms:.0f} ms; the drone's console "
          "text follows as it arrives:\n")
    text, polls, acked, replies = "", 0, 0, 0
    poll = bytes([UNUSED_PORT << 4, 0])

    def exchange(packet):
        nonlocal text, polls, acked, replies
        ok, pk = link.send(packet)
        polls += 1
        acked += ok
        if pk:
            port, channel = pk[0] >> 4, pk[0] & 0x03
            if port == CONSOLE_PORT:
                chunk = pk[1:].decode("utf-8", "replace")
                text += chunk
                sys.stdout.write(chunk)
                sys.stdout.flush()
            elif port == LINK_PORT and channel == ECHO_CHANNEL and pk[1:2] == b"e":
                replies += 1
        time.sleep(args.poll_ms / 1000)
        return ok

    try:
        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            exchange(poll)
        # Echo replies queue behind any console text the drone still holds: drain it first, polling fast (the
        # polls are dropped on arrival, so fast is safe), until 0.3 s pass without console text.
        args.poll_ms, drained, end = 5.0, time.monotonic(), time.monotonic() + 15
        while time.monotonic() < end and time.monotonic() - drained < 0.3:
            before = len(text)
            exchange(poll)
            if len(text) != before:
                drained = time.monotonic()
        for i in range(3):  # too few to fill the firmware's 16-packet queue, even if nothing serves it
            for _ in range(5):  # resend until acknowledged, as cflib does
                if exchange(bytes([LINK_PORT << 4 | ECHO_CHANNEL]) + b"e" + bytes([i])):
                    break
        end = time.monotonic() + 3
        while time.monotonic() < end and replies < 3:
            exchange(poll)
    except KeyboardInterrupt:
        pass
    finally:
        link.close()

    print("\n\nsummary:")
    if acked == 0:
        print("  radio chip     : NO ANSWER - the drone is off, in bootloader mode (blinking blue M2), on another "
              "channel, or out of range")
        return 1
    starts = text.count("is up and running")
    print(f"  radio chip     : answered {acked} of {polls} polls")
    print(f"  start-ups seen : {starts}" + ("  <- it restarted while being read" if starts > 1 else ""))
    key, repeats = [], {}
    for line in text.splitlines():
        if any(k in line for k in KEY_LINES):
            label = re.sub(r"\s*\(\d+\)\s*$", "", line.strip())  # 'rate off (95)' and 'rate off (96)': one entry
            repeats[label] = repeats.get(label, 0) + 1
            if repeats[label] == 1:
                key.append(label)
    key = [k + (f" (x{repeats[k]})" if repeats[k] > 1 else "") for k in key]
    print("  self-test etc. : " + (" | ".join(key) if key else "no self-test lines yet (run it again to read more)"))
    if "<F>" in text:
        print("  console        : the drone's console queue overflowed (<F>), so some lines are missing")
    print(f"  main processor : answered {replies} of 3 echo requests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
