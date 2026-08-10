import unittest
from datetime import datetime

import incident_timeline as it


class ParseTests(unittest.TestCase):
    def test_iso_z(self):
        self.assertEqual(it.parse_timestamp("2026-08-01T09:14:00Z"), datetime(2026, 8, 1, 9, 14, 0))

    def test_epoch_seconds(self):
        self.assertEqual(it.parse_timestamp(0), datetime(1970, 1, 1, 0, 0, 0))

    def test_epoch_millis(self):
        self.assertEqual(it.parse_timestamp(1000), datetime(1970, 1, 1, 0, 16, 40))
        self.assertEqual(it.parse_timestamp(1000_000_000_000 + 1), datetime(2001, 9, 9, 1, 46, 40, 1000))

    def test_common_format(self):
        self.assertEqual(it.parse_timestamp("2026-08-01 09:14:00"), datetime(2026, 8, 1, 9, 14, 0))

    def test_bad_raises(self):
        with self.assertRaises(ValueError):
            it.parse_timestamp("not a time")


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"timestamp": "2026-08-01T10:00:00Z", "phase": "contain", "event": "isolated"},
            {"timestamp": "2026-08-01T09:00:00Z", "phase": "detect", "event": "alert"},
            {"timestamp": "2026-08-01T12:00:00Z", "phase": "recover", "event": "restored"},
        ]
        self.events = it.build_timeline(self.rows)
        self.m = it.metrics(self.events)

    def test_sorted(self):
        self.assertEqual([e["event"] for e in self.events], ["alert", "isolated", "restored"])

    def test_total_duration(self):
        self.assertEqual(self.m["total_duration_s"], 3 * 3600)

    def test_time_to_contain(self):
        self.assertEqual(self.m["response"]["time_to_contain_s"], 3600)

    def test_time_to_recover(self):
        self.assertEqual(self.m["response"]["time_to_recover_s"], 3 * 3600)


class HumanTests(unittest.TestCase):
    def test_human(self):
        self.assertEqual(it.human_duration(3661), "1h 1m 1s")
        self.assertEqual(it.human_duration(45), "45s")


if __name__ == "__main__":
    unittest.main()
