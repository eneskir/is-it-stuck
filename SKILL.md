---
name: is-it-stuck
description: Notices when a long background job stops producing output, so a stuck job is found within minutes. Use it whenever you start a job in the background that should take more than about five minutes (render, encode, build, export, training, full test run, big download) and when the user says "watch this job", "tell me if it gets stuck" or "is it stuck?".
---

# Watch a long job

1. Make sure the job writes to something you can watch: a log file or an output folder. If it does not, send its output to a log.
2. Start the job in the background. Then start the watcher, also in the background, as a command of its own:
   `python <this folder>/is_it_stuck.py --minutes <expected minutes> <log or output folder> [...]`
   It sees files directly inside a folder, not deeper ones. If the job is silent for long stretches, set `--quiet <minutes>`.
3. The job ends first: stop the watcher.
4. The watcher ends first, with a code other than 0. That is its message, not an error of its own:
   - 2 `STOPPED`: read the end of the log and check whether the job still runs. It may have just finished. If it is stuck, find the cause before you start it again.
   - 3 `LATE`: it still moves, so let it run. Tell the user the new expected time and start the watcher again.
   - 4 `NOT FOUND`: the path is wrong, or the job never started writing.
   - 1: the call itself was wrong. Correct it and start the watcher again.
5. Never stop a job that you did not start.
