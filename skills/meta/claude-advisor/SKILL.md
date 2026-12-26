---
name: claude-advisor
description: Lets the agent that does the work ask Claude (through `claude -p`, read-only) for advice at fixed points of a task, such as before the first write and before it says the work is finished. Only the user starts this skill, by calling it by name; an agent never starts it by itself and never suggests that it is on.
disable-model-invocation: true
---

# Claude advisor

You do the work. Claude advises: it reads the project, this session and the changes, gives a verdict and at most five points, and changes nothing. The user turned this on for this session. You decide nothing about whether to ask: you ask at the three points below.

`<skill>` is this skill's base directory. It works in OpenCode, Command Code and Vibe. Claude can take minutes, so give each `--point` command the longest time your shell tool allows:

- OpenCode and Command Code: `timeout` 600000 (milliseconds)
- Vibe: `timeout_seconds` 300

For the user: this pays on long tasks. On a small one, two consults cost about as much as Claude doing it; and when Opus already leads the work, an Opus advisor adds little. The history and the changes go to Anthropic. Secret files (`.env*`, `*.pem`, `*.key`) and known kinds of keys are kept out, which lowers the risk but does not remove it.

## 1. Turn it on

Do this first, before anything else, in the project's folder:

```bash
python3 <skill>/scripts/advise.py --on
```

If the user named a number of consults, add `--limit <number>`. Then tell the user in one line what it printed, such as "advisor on, 0/5 used". Outside OpenCode it also prints a word like `advisor-1f…`: that is how the script finds this session, so do not hide the output. If it prints a `cause=`, tell the user that instead.

## 2. Ask at three points

| Point | When | Write in the question |
|---|---|---|
| `plan` | After you read the code, before your first write | Your approach, the files you will change, how you will prove it works |
| `stuck` | The same check failed twice after a fix | What you tried, and the failing output |
| `done` | The work is saved and its checks ran, before you say it is finished | What was asked, what you did, the command that proves each claim |

```bash
python3 <skill>/scripts/advise.py --point plan <<'QUESTION'
<your question>
QUESTION
```

- Keep the quotes around `'QUESTION'`: without them the shell runs parts of your text.
- Write the whole plan in the question. Claude cannot see a message you have not finished.
- Run the command yourself, not through a subagent. Change no file until the answer is here.
- Files already changed when the user turned this on: ask `plan` now, about the direction so far.
- Several parts: one `plan` for the whole, one `done` after each part.
- Skip `plan` only when one file changes and the user already said what to change. Skip everything when no file changes.
- The user asks for a consult: use the nearest point, put the user's question in, and add `--tier standard`, or the tier the user names (`quick`, `standard`, `deep`). Never use `--tier` on your own.

## 3. Follow the answer

| Verdict | What you do |
|---|---|
| `go` | Go on |
| `change` | Make the changes and run the check named with each point. After `done`, ask `done` once more. If that second answer is `change` again, make the changes, list what is left in your report, and do not ask a third time |
| `stop` | Change nothing more and ask the user. If nobody is there, end your turn and say why. `stop` always holds, also the second time |

You stay in charge. If a file or a test contradicts a point, do not follow it and do not drop it in silence: ask the same point once more and name the conflict.

## The number of consults

The default is 5, and the last one is kept for `done`. Only the user raises it: when they say "5 more", run `advise.py --limit +5`; when they say 12, `--limit 12`. When they want the advisor off, run `--limit 0` and stop asking.

If the work has more than two parts, propose a number once, after reading the code, as plain text, and go on without waiting:

| Parts | 3 | 4 | 5 | 6 | 8 | 10 |
|---|---|---|---|---|---|---|
| Propose | 6 | 7 | 8 | 10 | 13 | 16 |

## When there is no advice

The last lines say `status=` and `cause=`. After any failure go on and report the point as "not reviewed"; at `stuck`, ask the user. Do not call Claude another way.

| Cause | Meaning |
|---|---|
| `not-turned-on` | No message from the user in this session calls this skill. Go on without it |
| `no-session` | This session's history was not found. Run `--on` once more and ask again; if that fails too, go on without it |
| `no-question` | Nothing came on stdin. Ask again with the question |
| `limit`, `raise-needs-user` | No consult is left for this point, and only the user can raise the number |
| `claude-not-found`, `not-logged-in` | The user must install Claude Code or run `claude` and log in |
| `usage-limit` | The Claude plan is used up until the time shown |
| `wrong-model`, `wrong-tools` | Something other than the expected read-only Claude answered. The answer was thrown away; tell the user |
| `git-failed`, `files-failed` | The work could not be shown to Claude, for the reason in brackets. Fix that if it is yours to fix, then ask again |
| `no-answer` | Claude gave no usable answer. Ask once more, then go on |

`status=skipped` means a small edit after a `go`: it is not reviewed again.

## The final report

Run `python3 <skill>/scripts/advise.py --summary` and put its lines in your report, in the user's language. Then list each point of the last advice with "done" or "not done, because …".

## In a `foreman` job

When the user also called `foreman`, read `<skill>/references/with-foreman.md` before the intake.

## Settings

`advise.py --setup` writes `~/.config/claude-advisor/config.toml`: the model and effort of each tier, the limits, and `deep_paths`, folders whose changes get the deepest review.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a wrong refusal, a rule that did not fit real work), keep one line for it in the conversation as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script, brief or rule> · <stage>`

At the end of the run, if there is any line, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. If `report-skill-issue` is not installed, list the lines in your final report instead.
