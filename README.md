# is-it-stuck

> **This skill has moved.** It lives with all the others in [one repository](https://github.com/eneskir/one-braincell-addons/tree/main/skills/is-it-stuck) and is kept up to date there.

You ask your AI tool to run something that takes an hour. It gets stuck in the first minute, and nobody notices until the hour is over. is-it-stuck looks at what the job writes and ends as soon as that stops moving. The AI tool wakes up and can look for the cause.

It only reads the size and the time of files. It never touches the job itself. It is one small Python file and needs Python 3.10 or newer, nothing else.

## Set it up

In Claude Code, type these two lines:

```
/plugin marketplace add eneskir/one-braincell-addons
/plugin install is-it-stuck@one-braincell-addons
```

Or copy it into your skills folder:

```
git clone https://github.com/eneskir/is-it-stuck "$HOME/.claude/skills/is-it-stuck"
```

Claude then uses it by itself when it starts a long job, or when you say "watch this job".

Another tool: clone it anywhere and add this line to the tool's instruction file, with your own path.

```
When you start a job that takes more than a few minutes, also run in the background: python <path>/is_it_stuck.py --minutes <expected minutes> <log or output folder>. If it ends before the job does, look at the job at once.
```

This only helps if the tool continues by itself when a background command ends. Claude Code does, tried on Windows. Codex and the others have not been tried, and neither have macOS and Linux.

## Use it by hand

```
python is_it_stuck.py --minutes 60 render.log frames/
```

You can name several files and folders. In a folder it sees the files directly inside, not those in deeper folders.

| It ends with | Exit code | Meaning |
|---|---|---|
| `STOPPED` | 2 | Nothing moved for the quiet limit. |
| `LATE` | 3 | Twice the expected time is over, and the job is still moving. |
| `NOT FOUND` | 4 | The quiet limit is over and there is nothing to watch. |

The quiet limit is a tenth of the expected time, at least 3 and at most 10 minutes. `--quiet 15` sets it to 15 minutes. Do this for a job that writes rarely.

It cannot tell a finished job from a stuck one, since both stop writing. The AI tool stops it when the job ends. It also cannot see a job that keeps writing the same error; that looks like movement.

## Tests

Run `python -B -m unittest` in this folder.

License: [MIT](LICENSE).
