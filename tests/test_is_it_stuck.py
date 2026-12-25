"""Each way a job can go ends the watch with its own exit code."""

import contextlib
import io
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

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

    def test_a_wrong_time_is_refused_with_a_code_of_its_own(self):
        for given in ([], ["--minutes", "0"], ["--minutes", "60m"], ["--minutes", "nan"], ["--minutes", "5", "--quiet", "0"],
                      ["--minutes", "5", "--every", "1e12"]):
            with self.subTest(given=given), self.assertRaises(SystemExit) as ended, contextlib.redirect_stderr(io.StringIO()):
                is_it_stuck.main([*given, "x"])
            self.assertEqual(ended.exception.code, 1)

    def follow(self, minutes, quiet, moves, sleeps=()):
        """The watch with a clock of its own: a look every 15 s, the job moves in the seconds up to `moves`."""
        clock = [0]
        awake = [0]

        def sleep(seconds):
            clock[0] += seconds
            awake[0] += seconds
            if awake[0] in sleeps:
                clock[0] += 3600

        said = io.StringIO()
        with (mock.patch.object(is_it_stuck.time, "sleep", sleep), mock.patch.object(is_it_stuck.time, "monotonic", lambda: clock[0]),
              mock.patch.object(is_it_stuck, "reading", lambda paths: {"log": min(awake[0], moves)} if moves is not None else {}),
              contextlib.redirect_stdout(said)):
            return is_it_stuck.watch(["log"], minutes, quiet, 15), said.getvalue()

    def test_a_short_job_that_never_moved_is_not_called_moving(self):
        self.assertEqual(self.follow(1, 3, None)[0], 4)
        self.assertEqual(self.follow(1, 3, 0)[0], 2)
        self.assertEqual(self.follow(1, 3, 60)[0], 2)
        self.assertEqual(self.follow(1, 3, 600)[0], 3)

    def test_a_computer_that_slept_is_not_a_job_that_stood_still(self):
        code, said = self.follow(10, 3, 300, sleeps=(60, 120))
        self.assertEqual((code, said), (2, "STOPPED: nothing moved for 3.0 min, 8.5 min after the start\n"))


if __name__ == "__main__":
    unittest.main()
