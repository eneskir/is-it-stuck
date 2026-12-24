"""Watch what a long background job writes and end as soon as it stops moving, so the session that waits wakes up.

  python is_it_stuck.py --minutes <expected minutes> <file or folder> [...]

Run it in the background beside the job, and stop it when the job ends. It only reads sizes and times; it never
touches the job. Moving = a watched file, or a file directly inside a watched folder, changed size or time.
Quiet limit: a tenth of the expected time, at least 3 and at most 10 minutes; --quiet <minutes> sets another one.
Exit: 2 nothing moved for the quiet limit, 3 still moving at twice the expected time, 4 nothing to watch is there.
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
    start = moved = time.monotonic()
    last = reading(paths)
    while True:
        time.sleep(every)
        now = time.monotonic()
        new = reading(paths)
        if new != last:
            last, moved = new, now
        if now - moved >= quiet * 60:
            if not new:
                print(f"NOT FOUND: none of the watched paths holds a file, {(now - start) / 60:.1f} min after the start")
                return 4
            print(f"STOPPED: nothing moved for {(now - moved) / 60:.1f} min, {(now - start) / 60:.1f} min after the start")
            return 2
        if now - start >= expected * 120:
            print(f"LATE: twice the expected time ({expected * 2:g} min) is over and the job is still moving")
            return 3


def main(argv=None):
    parser = argparse.ArgumentParser(description="End when a job's output stops moving.")
    parser.add_argument("--minutes", type=float, required=True, help="how long the job should take")
    parser.add_argument("--quiet", type=float, help="minutes without a change that count as stopped")
    parser.add_argument("--every", type=float, default=15, help="seconds between two looks")
    parser.add_argument("path", nargs="+", help="a file or folder the job writes to")
    given = parser.parse_args(argv)
    if given.minutes <= 0 or (given.quiet is not None and given.quiet <= 0) or given.every <= 0:
        parser.error("times must be above zero")
    return watch(given.path, given.minutes, given.quiet or quiet_limit(given.minutes), given.every)


if __name__ == "__main__":
    sys.exit(main())
