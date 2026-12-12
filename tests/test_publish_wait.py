import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import publish


class ScheduledQueueWaitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "queue").mkdir()
        (self.root / "state").mkdir()
        self.day = "2026-12-12"

    def add_queue(self, scheduled_at, text="Unique scheduled post"):
        path = self.root / "queue" / f"{self.day}-090000.json"
        path.write_text(json.dumps({
            "date": self.day,
            "scheduled_at": scheduled_at,
            "text": text
        }))
        return path

    def test_waits_until_scheduled_minute(self):
        due = dt.datetime(2026, 12, 12, 9, 0, tzinfo=dt.timezone.utc)
        clock = [due - dt.timedelta(seconds=25)]
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            clock[0] += dt.timedelta(seconds=seconds)

        self.add_queue("2026-12-12T09:00:00+00:00")
        with patch.object(publish, "ROOT", self.root):
            publish.wait_for_scheduled_queue(
                self.day, max_wait_seconds=120, poll_seconds=10,
                now_fn=lambda: clock[0], sleep_fn=sleep
            )

        self.assertEqual(clock[0], due)
        self.assertEqual(sleeps, [10, 10, 5])

    def test_does_not_wait_beyond_bounded_window(self):
        start = dt.datetime(2026, 12, 12, 8, 0, tzinfo=dt.timezone.utc)
        clock = [start]
        sleeps = []
        self.add_queue("2026-12-12T09:00:00+00:00")

        with patch.object(publish, "ROOT", self.root):
            publish.wait_for_scheduled_queue(
                self.day, max_wait_seconds=30, poll_seconds=10,
                now_fn=lambda: clock[0],
                sleep_fn=lambda seconds: sleeps.append(seconds)
            )

        self.assertEqual(sleeps, [])

    def test_does_not_wait_for_already_claimed_fingerprint(self):
        due = dt.datetime(2026, 12, 12, 9, 0, tzinfo=dt.timezone.utc)
        clock = [due - dt.timedelta(minutes=1)]
        sleeps = []
        self.add_queue("2026-12-12T09:00:00+00:00")
        digest = publish.fingerprint("Unique scheduled post")
        (self.root / "state" / f"{digest}.json").write_text(json.dumps({
            "status": "claimed", "fingerprint": digest
        }))

        with patch.object(publish, "ROOT", self.root):
            publish.wait_for_scheduled_queue(
                self.day, now_fn=lambda: clock[0],
                sleep_fn=lambda seconds: sleeps.append(seconds)
            )

        self.assertEqual(sleeps, [])

    def test_does_not_wait_after_scheduled_minute(self):
        start = dt.datetime(2026, 12, 12, 9, 1, tzinfo=dt.timezone.utc)
        sleeps = []
        self.add_queue("2026-12-12T09:00:00+00:00")

        with patch.object(publish, "ROOT", self.root):
            publish.wait_for_scheduled_queue(
                self.day, now_fn=lambda: start,
                sleep_fn=lambda seconds: sleeps.append(seconds)
            )

        self.assertEqual(sleeps, [])


if __name__ == "__main__":
    unittest.main()
