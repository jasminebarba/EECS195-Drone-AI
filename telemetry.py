"""Generate a repeatable MAVLink trace and replay it over localhost UDP."""

from collections import Counter
from contextlib import ExitStack
from dataclasses import dataclass, field
from socket import AF_INET, SOCK_DGRAM, socket

from pymavlink.dialects.v20 import common as mav


def trace():
    encoder = mav.MAVLink(None, srcSystem=1, srcComponent=1)
    for i in range(10):
        yield encoder.heartbeat_encode(
            mav.MAV_TYPE_QUADROTOR, mav.MAV_AUTOPILOT_ARDUPILOTMEGA,
            0, 0, mav.MAV_STATE_STANDBY, 3,
        )
        yield encoder.global_position_int_encode(
            time_boot_ms=i * 1000, lat=336400000, lon=-1178400000,
            alt=15000, relative_alt=2000 + 100 * i, vx=0, vy=0, vz=0, hdg=65535,
        )
        yield encoder.battery_status_encode(
            id=0, battery_function=0, type=0, temperature=32767,
            voltages=[12000] + [65535] * 9, current_battery=-1,
            current_consumed=-1, energy_consumed=-1, battery_remaining=100 - 5 * i,
        )


def replay(messages, *, relay=True):
    """Bind every endpoint before sending so no startup sleeps are needed."""
    encoder = mav.MAVLink(None, srcSystem=1, srcComponent=1)
    decoder = mav.MAVLink(None)
    with ExitStack() as stack:
        sender, router, receiver = [
            stack.enter_context(socket(AF_INET, SOCK_DGRAM)) for _ in range(3)
        ]
        for endpoint in (sender, router, receiver):
            endpoint.bind(("127.0.0.1", 0))
            endpoint.settimeout(2)

        destination = router if relay else receiver
        for message in messages:
            packet = message.pack(encoder)
            encoder.seq = (encoder.seq + 1) % 256
            sender.sendto(packet, destination.getsockname())
            if relay:
                router.sendto(router.recv(4096), receiver.getsockname())
            yield decoder.decode(bytearray(receiver.recv(4096)))


@dataclass
class Summary:
    counts: Counter = field(default_factory=Counter)
    altitude_m: list[float] = field(default_factory=list)
    battery_pct: list[int] = field(default_factory=list)
    unknown_battery: int = 0

    def record(self, message):
        kind = message.get_type()
        self.counts[kind] += 1
        if kind == "GLOBAL_POSITION_INT":
            self.altitude_m.append(message.relative_alt / 1000)
        elif kind == "BATTERY_STATUS":
            value = message.battery_remaining
            if value == -1:  # MAVLink uses -1 for an unavailable estimate.
                self.unknown_battery += 1
            elif 0 <= value <= 100:
                self.battery_pct.append(value)
            else:
                raise ValueError(f"Invalid battery percentage: {value}")

    def report(self):
        return {
            "messages": dict(self.counts),
            "peak_relative_altitude_m": max(self.altitude_m, default=None),
            "minimum_battery_pct": min(self.battery_pct, default=None),
            "unknown_battery_readings": self.unknown_battery,
        }


def simulate():
    summary = Summary()
    for message in replay(trace()):
        summary.record(message)
    return summary.report()
