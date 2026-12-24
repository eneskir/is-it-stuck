"""Each way a job can go ends the watch with its own exit code."""

import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import is_it_stuck

SCRIPT = Path(is_it_stuck.__file__)
SECOND = 1 / 60


class IsItStuckTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.log = Path(folder.name) / "job.log"

    def write_for(self, seconds):
        def job():
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                with open(self.log, "a", encoding="utf-8") as log:
                    log.write("frame\n")
                time.sleep(0.1)
        thread = threading.Thread(target=job)
        thread.start()
        self.addCleanup(thread.join)

    def run_watch(self, minutes, quiet, *paths):
        start = time.monotonic()
        done = subprocess.run([sys.executable, "-B", str(SCRIPT), "--minutes", str(minutes), "--quiet", str(quiet),
                               "--every", "0.2", *map(str, paths)], capture_output=True, text=True, timeout=60)
        return done.returncode, done.stdout, time.monotonic() - start

    def test_a_job_that_never_moves(self):
        self.log.write_text("start\n", encoding="utf-8")
        code, said, _ = self.run_watch(10, 1.5 * SECOND, self.log)
        self.assertEqual((code, said.split(":")[0]), (2, "STOPPED"))

    def test_a_job_that_stops_later(self):
        self.write_for(3)
        code, said, took = self.run_watch(10, 1.5 * SECOND, self.log.parent)
        self.assertEqual((code, said.split(":")[0]), (2, "STOPPED"))
        self.assertGreater(took, 3)

    def test_a_job_that_keeps_moving_past_twice_its_time(self):
        self.write_for(5)
        code, said, _ = self.run_watch(1 * SECOND, 1.5 * SECOND, self.log)
        self.assertEqual((code, said.split(":")[0]), (3, "LATE"))

    def test_a_path_that_never_appears(self):
        code, said, _ = self.run_watch(10, 1 * SECOND, self.log)
        self.assertEqual((code, said.split(":")[0]), (4, "NOT FOUND"))

    def test_the_quiet_limit_stays_between_three_and_ten_minutes(self):
        self.assertEqual([is_it_stuck.quiet_limit(minutes) for minutes in (5, 50, 500)], [3, 5, 10])

    def test_a_time_of_zero_is_refused(self):
        for given in (["--minutes", "0"], ["--minutes", "5", "--quiet", "0"], ["--minutes", "5", "--every", "0"]):
            with self.subTest(given=given), self.assertRaises(SystemExit):
                is_it_stuck.main([*given, "x"])


if __name__ == "__main__":
    unittest.main()
