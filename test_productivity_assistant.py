import unittest
from datetime import datetime

from productivity_assistant import events_overlap, parse_datetime


class ProductivityAssistantTests(unittest.TestCase):
    def test_parse_datetime_iso_style(self):
        self.assertEqual(parse_datetime("2026-12-04 18:30"), datetime(2026, 12, 4, 18, 30))

    def test_parse_datetime_day_first(self):
        self.assertEqual(parse_datetime("04-12-2026 18:30"), datetime(2026, 12, 4, 18, 30))

    def test_invalid_datetime_raises(self):
        with self.assertRaises(ValueError):
            parse_datetime("tomorrow evening")

    def test_events_overlap_when_intersecting(self):
        self.assertTrue(events_overlap(
            datetime(2026, 12, 4, 15, 30), 60,
            datetime(2026, 12, 4, 15, 0), 60
        ))

    def test_events_do_not_overlap_when_adjacent(self):
        self.assertFalse(events_overlap(
            datetime(2026, 12, 4, 16, 0), 60,
            datetime(2026, 12, 4, 15, 0), 60
        ))

    def test_events_do_not_overlap_on_different_days(self):
        self.assertFalse(events_overlap(
            datetime(2026, 12, 5, 15, 0), 60,
            datetime(2026, 12, 4, 15, 0), 60
        ))


if __name__ == "__main__":
    unittest.main()
