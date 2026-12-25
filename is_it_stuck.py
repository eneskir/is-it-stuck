"""Watch what a long background job writes and end as soon as it stops moving, so the session that waits wakes up.

  python is_it_stuck.py --minutes <expected minutes> <file or folder> [...]

Run it in the background beside the job, and stop it when the job ends. It only reads sizes and times; it never
touches the job. Moving = a watched file, or something directly inside a watched folder, changed size or time.
Quiet limit: a tenth of the expected time, at least 3 and at most 10 minutes; --quiet <minutes> sets another one.
Exit: 2 nothing moved for the quiet limit, 3 still moving after twice the expected time, 4 nothing to watch is there,
1 the call itself was wrong.
"""
import argparse
import os
import sys
import time


def reading(paths):
    """The size and time of every watched file; what cannot be read is left out."""
    found = {}
    for path in paths:
        try:
            files = [os.path.join(path, name) for name in os.listdir(path)] if os.path.isdir(path) else [path]
        except OSError:
            continue
        for file in files:
            try:
                state = os.stat(file)
            except OSError:
                continue
            found[file] = (state.st_size, state.st_mtime_ns)
    return found


def quiet_limit(expected):
    return min(max(expected / 10, 3), 10)


def watch(paths, expected, quiet, every):
    now = moved = 0
    clock = time.monotonic()
    last = reading(paths)
    while True:
        time.sleep(every)
        before, clock = clock, time.monotonic()
        now += min(clock - before, every * 2)  # a computer that slept was not a job that stood still
        new = reading(paths)
        if new != last:
            last, moved = new, now
            if now >= expected * 120:
                print(f"LATE: twice the expected time ({expected * 2:g} min) is over and the job is still moving")
                return 3
        if now - moved >= quiet * 60:
            if not new:
                print(f"NOT FOUND: none of the watched paths holds a file, {now / 60:.1f} min after the start")
                return 4
            print(f"STOPPED: nothing moved for {(now - moved) / 60:.1f} min, {now / 60:.1f} min after the start")
            return 2


class Parser(argparse.ArgumentParser):
    def error(self, message):  # argparse would exit with 2, which means STOPPED here
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: {message}\n")


def above_zero(text):
    number = float(text)
    if not 0 < number <= 100000:
        raise ValueError(text)
    return number


def main(argv=None):
    parser = Parser(description="End when a job's output stops moving.")
    parser.add_argument("--minutes", type=above_zero, required=True, help="how long the job should take")
    parser.add_argument("--quiet", type=above_zero, help="minutes without a change that count as stopped")
    parser.add_argument("--every", type=above_zero, default=15, help="seconds between two looks")
    parser.add_argument("path", nargs="+", help="a file or folder the job writes to")
    given = parser.parse_args(argv)
    return watch(given.path, given.minutes, given.quiet or quiet_limit(given.minutes), given.every)


if __name__ == "__main__":
    sys.exit(main())
