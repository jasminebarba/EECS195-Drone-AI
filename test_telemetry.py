import unittest

from telemetry import Summary, replay, simulate, trace


class ReplayTests(unittest.TestCase):
    def test_direct_heartbeat(self):
        heartbeat, = replay([next(trace())], relay=False)
        self.assertEqual(heartbeat.get_type(), "HEARTBEAT")
        self.assertEqual(heartbeat.get_srcSystem(), 1)

    def test_router_preserves_payload_and_order(self):
        original = list(trace())
        received = list(replay(original))
        self.assertEqual([m.get_seq() for m in received], list(range(30)))
        self.assertEqual([bytes(m.get_msgbuf()) for m in received], [bytes(m.get_msgbuf()) for m in original])

    def test_summary(self):
        self.assertEqual(simulate(), {
            "messages": {"HEARTBEAT": 10, "GLOBAL_POSITION_INT": 10, "BATTERY_STATUS": 10},
            "peak_relative_altitude_m": 2.9,
            "minimum_battery_pct": 55,
            "unknown_battery_readings": 0,
        })

    def test_missing_battery_is_distinct_from_zero(self):
        summary = Summary()
        battery = list(trace())[2]
        battery.battery_remaining = -1
        summary.record(battery)
        self.assertIsNone(summary.report()["minimum_battery_pct"])
        self.assertEqual(summary.unknown_battery, 1)
        battery.battery_remaining = 0
        summary.record(battery)
        self.assertEqual(summary.report()["minimum_battery_pct"], 0)

    def test_invalid_percentage(self):
        battery = list(trace())[2]
        battery.battery_remaining = 101
        with self.assertRaises(ValueError):
            Summary().record(battery)

    def test_empty_trace(self):
        self.assertEqual(list(replay([])), [])
        self.assertIsNone(Summary().report()["peak_relative_altitude_m"])
