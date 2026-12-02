import unittest
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
from unittest.mock import patch

from productivity_assistant import (
    complete_task, daily_summary, events_overlap, parse_datetime
)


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

    def test_complete_task_prints_heading_on_new_line(self):
        data = {
            "tasks": [{"title": "Submit lab record", "due": None, "priority": "high", "done": False}],
            "events": [],
            "preferences": {"wellness_topics": ["hydration"]},
        }
        output = StringIO()
        with patch("builtins.input", return_value="1"), patch("productivity_assistant.save_data"):
            with redirect_stdout(output):
                complete_task(data)
        self.assertIn("\\nPENDING TASKS\\n1.", output.getvalue())
        self.assertTrue(data["tasks"][0]["done"])

    def test_daily_summary_prints_heading_on_new_line(self):
        data = {
            "tasks": [{"title": "Future task", "due": "2099-12-31T18:00", "priority": "medium", "done": False}],
            "events": [],
            "preferences": {"wellness_topics": ["hydration"]},
        }
        output = StringIO()
        with redirect_stdout(output):
            daily_summary(data)
        self.assertTrue(output.getvalue().startswith("\\nDAILY SUMMARY:"))
        self.assertIn("Overdue tasks: 0", output.getvalue())


if __name__ == "__main__":
    unittest.main()
