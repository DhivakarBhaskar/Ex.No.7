import unittest
from datetime import datetime, date
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

import productivity_assistant as app


class ProductivityAssistantTests(unittest.TestCase):
    def test_parse_datetime_iso(self):
        self.assertEqual(app.parse_datetime("2026-12-04 18:30"), datetime(2026, 12, 4, 18, 30))

    def test_parse_datetime_day_first(self):
        self.assertEqual(app.parse_datetime("04-12-2026 18:30"), datetime(2026, 12, 4, 18, 30))

    def test_invalid_datetime(self):
        with self.assertRaises(ValueError):
            app.parse_datetime("tomorrow evening")

    def test_natural_language_tomorrow_at_six(self):
        fixed_now = datetime(2026, 12, 4, 10, 0)
        self.assertEqual(app.parse_natural_datetime("Remind me tomorrow at 6 PM", fixed_now),
                         datetime(2026, 12, 5, 18, 0))

    def test_natural_language_explicit_date(self):
        fixed_now = datetime(2026, 12, 4, 10, 0)
        self.assertEqual(app.parse_natural_datetime("meet 2026-12-06 14:30", fixed_now),
                         datetime(2026, 12, 6, 14, 30))

    def test_event_overlap(self):
        self.assertTrue(app.events_overlap(datetime(2026, 12, 4, 15, 30), 60,
                                           datetime(2026, 12, 4, 15, 0), 60))

    def test_adjacent_events_do_not_overlap(self):
        self.assertFalse(app.events_overlap(datetime(2026, 12, 4, 16, 0), 60,
                                            datetime(2026, 12, 4, 15, 0), 60))

    def test_free_slots(self):
        data = {"events": [{"title": "Class", "start": "2026-12-04 10:00", "duration": 60}]}
        slots = app.find_free_slots(data, date(2026, 12, 4), duration=60)
        self.assertEqual(slots[0], (datetime(2026, 12, 4, 9, 0), datetime(2026, 12, 4, 10, 0)))
        self.assertEqual(slots[1], (datetime(2026, 12, 4, 11, 0), datetime(2026, 12, 4, 18, 0)))

    def test_add_task_persists_due_reminder(self):
        data = {"tasks": [], "events": [], "preferences": {}}
        with TemporaryDirectory() as directory:
            with patch.object(app, "DATA_FILE", Path(directory) / "data.json"):
                app.add_task(data, "Call mom", datetime(2026, 12, 5, 18, 0), "high")
                saved = app.load_data()
                self.assertEqual(saved["tasks"][0]["title"], "Call mom")
                self.assertFalse(saved["tasks"][0]["notified"])

    def test_preferences_filter_invalid_topics(self):
        data = {"tasks": [], "events": [], "preferences": {"wellness_topics": ["sleep"]}}
        with patch("builtins.input", side_effect=["sleep, invalid, breathing", ""]):
            with patch.object(app, "save_data"):
                app.update_preferences(data)
        self.assertEqual(data["preferences"]["wellness_topics"], ["sleep", "breathing"])


if __name__ == "__main__":
    unittest.main()
