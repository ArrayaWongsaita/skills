# Acceptance checks

What `consultant` must do, and where each check is tested. The skill is a text without a script, so most of what it must do shows only in a talk with a model: those checks are in [trial.md](trial.md). The Python tests check the text and the scripts of the trial. They never call a model.

```bash
uv run --no-project --python 3.12 --with pytest pytest skills/meta/consultant/tests -q
```

| # | Check | Tested in |
|---|---|---|
| 1 | Only the user starts it, by its name | `test_skill_md.py` |
| 2 | The wiki is read before the choice how much talk the work needs, because two of the three ways skip step 1; every step that the text names is there | `test_skill_md.py` |
| 3 | The last message has the sentence for the session that builds. The brief tells that session to leave `.consult/` out of its commits and to remind the user to close the job | `test_skill_md.py`, trial |
| 4 | It has at most 1,300 words and names nothing in the home folder. The list of problems does not lie in the folder that step 6 deletes | `test_skill_md.py` |
| 5 | Open work: an open question first, samples before the brief, a playback, and a brief that says whose each line is | trial, `booking` and `lesson` |
| 6 | Work with a model in the project: one sample and the playback in the first message | trial, `lesson`: **not seen yet** |
| 7 | A small job for fun: the same, and then it is built, without a brief | trial, `receipts` |
| 8 | Closing: what lasts goes to one place in the wiki after a yes, and the folder of the job is deleted | trial, `closing` |

The scripts of the trial:

| # | Check | Tested in |
|---|---|---|
| 9 | The consultant never gets the needs, neither in a message nor in a file. A run inside this repository is refused, and a talk in which it opened them all the same does not count | `test_talk.py` |
| 10 | The user sees the files of the last turn, and answers as JSON; an answer that is none is asked for once more | `test_talk.py` |
| 11 | A talk ends one turn after the yes to a finished brief, which can lie in `.consult/<slug>/`; a draft is not finished. A small job ends the same way after it was built | `test_talk.py` |
| 12 | A limit of the plan is not taken for an answer, and neither is what an earlier call left behind. The talk keeps what it has and goes on with `--more`, without the skill if it began without it. When there is no talk to go on with, it says so | `test_models.py`, `test_talk.py` |
| 13 | Without the skill superpowers is off, and a talk that has it all the same does not count. An earlier text can be played in the place of this one | `test_models.py`, `test_talk.py` |
| 14 | The judge gets the brief, the files that it names, the wiki, the talk and what counts for each need, and is not told whether a skill was there. When it leaves a need out there is no score | `test_score.py` |
| 15 | The weights, a verdict changed by hand, a talk without a result | `test_score.py` |
| 16 | Every made-up job is complete, and its wiki passes `wiki.py check` | `test_talk.py` |
| 17 | A test that names no stand-in does not reach the real `claude` or `cmd` | `test_models.py` |
| 18 | What a played user says yes to does not reach GitHub | `test_models.py` |
