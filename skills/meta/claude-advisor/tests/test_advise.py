import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
SECRET = "sk-ant-" + "a1" * 15
ID = ["-c", "user.name=t", "-c", "user.email=t@example.com"]


class World:
    """A project, a session and a stand-in Claude, driven through the real command line."""

    def __init__(self, root, program):
        self.root = root
        self.project = root / "project"
        self.project.mkdir()
        self.export = root / "export.json"
        self.reply = root / "reply.json"
        self.inputs = root / "inputs"
        self.inputs.mkdir()
        self.opencode = program("opencode", f"print(open({str(self.export)!r}, encoding='utf-8').read())")
        self.claude = program("claude", f"""
            folder = {str(self.inputs)!r}
            open(os.path.join(folder, str(len(os.listdir(folder)))), "w", encoding="utf-8").write(
                json.dumps(sys.argv) + "\\n" + sys.stdin.read())
            print(open({str(self.reply)!r}, encoding="utf-8").read())
        """)
        self.messages = []
        self.info = {"id": "ses_1"}
        self.user("Use claude-advisor. Build the shop.")
        self.answers("go")

    def _save(self):
        self.export.write_text(json.dumps({"info": self.info, "messages": self.messages}), encoding="utf-8")

    def user(self, text):
        self.messages.append({"type": "user", "text": text, "time": {"created": int(time.time() * 1000)}})
        self._save()

    def tool(self, name, output="ok", **input):
        part = {"type": "tool", "name": name, "state": {"status": "completed", "input": input,
                                                        "content": [{"type": "text", "text": output}]}}
        self.messages.append({"type": "assistant", "content": [part], "time": {"created": int(time.time() * 1000)}})
        self._save()

    def answers(self, verdict, *points):
        self._reply({"is_error": False, "structured_output": {"verdict": verdict, "points": list(points)},
                     "total_cost_usd": 0.4, "usage": {"input_tokens": 9}})

    def fails(self, text):
        self._reply({"is_error": True, "result": text})

    def _reply(self, result):
        events = [{"type": "system", "subtype": "init", "tools": ["Read", "Grep", "Glob"]},
                  {"type": "assistant", "message": {"model": "claude-opus-5-6"}}, {"type": "result", **result}]
        self.reply.write_text("\n".join(json.dumps(e) for e in events), encoding="utf-8")

    def git(self, *args):
        subprocess.run(["git", *ID, *args], cwd=self.project, check=True, capture_output=True)

    def start_git(self):
        self.git("init", "-q")
        self.write("a.ts", "one\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")

    def write(self, name, text):
        (self.project / name).write_text(text, encoding="utf-8")

    def run(self, *args, question=None, session="ses_1", cwd=None):
        env = {k: v for k, v in os.environ.items() if k != "OPENCODE_SESSION_ID"}
        if session:
            env["OPENCODE_SESSION_ID"] = session
        return subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "advise.py"), *args, "--config", str(self.root / "config.toml"),
             "--records", str(self.root / "records"), "--claude", str(self.claude), "--opencode", str(self.opencode)],
            input=question or "", capture_output=True, text=True, encoding="utf-8", cwd=cwd or self.project, env=env)

    def ask(self, point, question="Is this right?", *args, **more):
        return self.run("--point", point, *args, question=question, **more)

    @property
    def asked(self):
        return [(self.inputs / str(i)).read_text(encoding="utf-8") for i in range(len(list(self.inputs.iterdir())))]


@pytest.fixture
def world(tmp_path, program):
    made = World(tmp_path, program)
    made.start_git()
    return made


def test_on_confirms(world):
    run = world.run("--on")
    assert run.returncode == 0 and "advisor on, 0/5 used" in run.stdout and "Next:" in run.stdout
    assert "advisor on, 0/12 used" in world.run("--on", "--limit", "12").stdout


def test_not_turned_on_never_starts_claude(world):
    world.messages.clear()
    world.user("Build the shop.")
    for run in (world.run("--on"), world.ask("plan")):
        assert run.returncode == 1 and "cause=not-turned-on" in run.stdout
    assert world.asked == []


def test_a_session_started_by_an_agent_is_refused(world):
    world.info["parentID"] = "ses_0"
    world._save()
    assert "cause=not-turned-on" in world.ask("plan").stdout


def test_no_session_id(world):
    run = world.ask("plan", session=None)
    assert run.returncode == 1 and "cause=no-session" in run.stdout


def test_empty_question(world):
    run = world.ask("plan", " \n")
    assert run.returncode == 1 and "cause=no-question" in run.stdout and world.asked == []


def test_plan_end_to_end(world):
    world.answers("change", {"problem": "No rollback", "check": "run the test", "file": "a.ts", "line": 3})
    run = world.ask("plan")
    assert run.returncode == 0, run.stderr
    lines = run.stdout.splitlines()
    status = next(line for line in lines if line.startswith("status="))
    assert status.startswith("status=done exit=0 point=plan tier=standard verdict=change calls=1/5 advice=")
    text = Path(status.split("advice=")[1]).read_text()
    assert "a.ts:3" in text and "No rollback" in text and "run the test" in text and text.strip() in run.stdout
    assert lines[-1].startswith("Next:")
    assert run.stdout.index("Change no file until the answer is here") < run.stdout.index("No rollback")


def test_the_waiting_line_is_printed_before_claude_answers(world, program):
    world.claude = program("slow", "time.sleep(30)")
    env = {**os.environ, "OPENCODE_SESSION_ID": "ses_1"}
    process = subprocess.Popen(
        [sys.executable, str(SKILL / "scripts" / "advise.py"), "--point", "plan", "--records", str(world.root / "r"),
         "--config", "none", "--claude", str(world.claude), "--opencode", str(world.opencode)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=world.project, env=env)
    process.stdin.write("q")
    process.stdin.close()
    assert "Change no file until the answer is here" in process.stdout.readline()
    process.terminate()
    assert process.wait(timeout=15) != 0


def test_first_consult_records_the_start_when_on_was_forgotten(world):
    world.ask("plan")
    world.write("b.ts", "NEWFILE\n")
    world.git("add", "-A")
    world.git("commit", "-qm", "part")
    world.ask("done")
    assert "+NEWFILE" in world.asked[1]


def test_input_order_and_masking(world):
    world.write("AGENTS.md", "HOUSE RULES")
    world.write("CLAUDE.md", "@AGENTS.md\n")
    world.run("--on")
    world.ask("plan", "first question")
    world.write("b.ts", f"const k = '{SECRET}'\n")
    world.tool("bash", output=f"printed {SECRET}", command="env")
    world.answers("go")
    world.ask("done", "QUESTION `rm -rf` $HOME 'quoted'")
    text = world.asked[1]
    marks = ["HOUSE RULES", "Build the shop.", "CALL bash", "diff --git", "Verdict: go", "QUESTION `rm -rf` $HOME 'quoted'"]
    places = [text.index(mark) for mark in marks]
    assert places == sorted(places)
    assert SECRET not in text and "[REDACTED:" in text
    assert "The project's CLAUDE.md" not in text


def test_done_covers_only_what_changed_since_the_last_done(world):
    world.run("--on")
    world.write("one.ts", "PART1\n" * 20)
    world.ask("done")
    world.write("two.ts", "PART2\n" * 20)
    world.ask("done")
    assert "+PART1" in world.asked[0]
    assert "+PART2" in world.asked[1] and "+PART1" not in world.asked[1]


def test_a_failed_done_does_not_move_the_start(world):
    world.run("--on")
    world.write("one.ts", "PART1\n" * 20)
    world.fails("API Error: 529")
    world.ask("done")
    world.answers("go")
    world.ask("done")
    assert "+PART1" in world.asked[1]


def test_quick_sends_no_old_calls_but_the_users_words(world):
    world.tool("bash", output="OLDOUTPUT", command="old")
    world.answers("change", {"problem": "FIRSTPOINT", "check": "c"})
    world.write("one.ts", "PART1\n" * 20)
    world.ask("done")
    time.sleep(0.01)
    world.tool("bash", output="NEWOUTPUT", command="new")
    world.write("two.ts", "FIX\n")
    world.answers("go")
    run = world.ask("done")
    assert "tier=quick" in run.stdout and '"medium"' in world.asked[1]
    assert "Build the shop." in world.asked[1] and "NEWOUTPUT" in world.asked[1] and "FIRSTPOINT" in world.asked[1]
    assert "OLDOUTPUT" not in world.asked[1] and "+PART1" not in world.asked[1] and "+FIX" in world.asked[1]


def test_small_edit_after_go_is_skipped(world):
    world.write("one.ts", "PART1\n" * 20)
    world.ask("done")
    world.write("two.ts", "x\n")
    run = world.ask("done")
    assert run.returncode == 0 and "status=skipped" in run.stdout and "calls=1/5" in run.stdout
    assert len(world.asked) == 1
    assert "status=done" in world.ask("done", "the user asked", "--tier", "standard").stdout


def test_failure_is_not_counted(world):
    world.fails("You've hit your session limit · resets 3:45pm")
    run = world.ask("plan")
    assert run.returncode == 1 and "status=failed exit=1 cause=usage-limit" in run.stdout
    assert "calls=0/5" in run.stdout and "3:45pm" in run.stdout and "not reviewed" in run.stdout


def test_without_git(tmp_path, program):
    world = World(tmp_path, program)
    world.tool("write", path="shop.ts", content="x")
    run = world.ask("done")
    assert "status=done" in run.stdout and "diff=none" in run.stdout
    assert "Files edited (no git here): shop.ts" in world.asked[0]


def test_files_changed_before_it_was_turned_on_are_marked(world):
    world.write("early.ts", "EARLY\n")
    world.run("--on")
    world.ask("plan")
    assert "+EARLY" in world.asked[0] and "Already changed when the advisor was turned on: early.ts" in world.asked[0]


def test_limit_zero_turns_it_off_and_on_again(world):
    assert "limit is now 0" in world.run("--limit", "0").stdout
    assert "cause=limit" in world.ask("done").stdout and world.asked == []
    assert "cause=raise-needs-user" in world.run("--on").stdout
    time.sleep(0.01)
    world.user("turn claude-advisor on again")
    assert "advisor on, 0/5 used" in world.run("--on").stdout


def test_raise_without_a_new_user_message_is_refused(world):
    world.ask("plan")
    run = world.run("--limit", "+5")
    assert run.returncode == 1 and "cause=raise-needs-user" in run.stdout and "/5" in run.stdout
    time.sleep(0.01)
    world.user("5 more")
    assert "limit is now 10" in world.run("--limit", "+5").stdout


@pytest.mark.parametrize("value", ["-1", "x", "+", "1.5"])
def test_a_wrong_limit_is_a_usage_error(world, value):
    assert world.run(f"--limit={value}").returncode == 2


def test_summary(world):
    world.run("--on", "--limit", "8")
    world.ask("plan")
    world.write("one.ts", "PART1\n" * 20)
    world.ask("done")
    world.write("two.ts", "x\n")
    world.ask("done")
    world.fails("Not logged in · Please run /login")
    world.ask("stuck")
    text = world.run("--summary").stdout
    assert "2/8 consults used" in text and "limit 5 -> 8" in text
    assert "plan: go (standard)" in text and "done: skipped" in text
    assert "stuck: not reviewed (not-logged-in)" in text
    assert "Changed after the last review: two.ts" in text


def test_summary_without_a_review_says_so(world):
    world.run("--on")
    world.write("one.ts", "x\n")
    assert "No `done` review. Changed: one.ts" in world.run("--summary").stdout


def test_the_sent_input_is_not_kept(world):
    world.tool("bash", output="PRIVATE_OUTPUT", command="x")
    world.ask("plan", "PRIVATE_QUESTION")
    assert "PRIVATE_OUTPUT" in world.asked[0]
    for path in (world.root / "records").rglob("*"):
        assert not path.is_file() or "PRIVATE_" not in path.read_text()


def test_the_folder_of_the_start_is_used_from_anywhere(world, tmp_path):
    world.run("--on")
    world.write("b.ts", "NEWFILE\n")
    world.ask("done", cwd=tmp_path)
    assert "+NEWFILE" in world.asked[0]


def test_setup_and_a_broken_config(world):
    assert "config.toml" in world.run("--setup").stdout
    assert "already there" in world.run("--setup").stdout
    (world.root / "config.toml").write_text("max_cals = 1")
    run = world.ask("plan")
    assert run.returncode == 2 and "max_cals" in run.stderr and "Traceback" not in run.stderr


# Command Code and Vibe: the session is found by the word that `--on` prints


def on_in(world, write, extra_env, *args):
    """Turn it on, and put what was printed where the program would save it."""
    env = {k: v for k, v in os.environ.items() if k not in ("OPENCODE_SESSION_ID", "VIBE_SESSION", "VIBE_HOME")}
    env.update(HOME=str(world.root / "home"), **extra_env)

    def run(*more, question=""):
        return subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "advise.py"), *more, "--config", "none", "--records",
             str(world.root / "records"), "--claude", str(world.claude)],
            input=question, capture_output=True, text=True, encoding="utf-8", cwd=world.project, env=env)

    first = run("--on", *args)
    write(first.stdout)
    return first, run


@pytest.mark.parametrize("program_name", ["cmd", "vibe"])
def test_plan_end_to_end_with_a_marker(world, program_name):
    from test_find_session import cmd_line, effect, message, text, write_cmd, write_vibe
    home = world.root / "home"

    def write(printed, user="/claude-advisor 7 MARKED WISH"):
        if program_name == "cmd":
            write_cmd(home, world.project, "s1", cmd_line("user", text(user)), cmd_line("user", text(printed), source="tool"))
        else:
            write_vibe(home / ".vibe", world.project, "s1", saved=[message("user", user, 1), effect(1, "on", printed, 2)])

    extra = {"VIBE_SESSION": "1"} if program_name == "vibe" else {}
    first, run = on_in(world, write, extra, "--limit", "7")
    assert "advisor on, 0/7 used" in first.stdout
    world.write("b.ts", "NEWFILE\n")
    world.git("add", "-A")
    world.git("commit", "-qm", "part")
    asked = run("--point", "done", question="Is this right?")
    assert "status=done" in asked.stdout and "calls=1/7" in asked.stdout, asked.stdout + asked.stderr
    assert "MARKED WISH" in world.asked[0] and "+NEWFILE" in world.asked[0]
    write(first.stdout, user="build it")
    assert "cause=not-turned-on" in run("--point", "plan", question="x").stdout


def test_a_key_that_is_cut_in_the_middle_is_masked_first(world):
    key = "-----BEGIN PRIVATE KEY-----\n" + "KEYBODY\n" * 300 + "-----END PRIVATE KEY-----"
    world.tool("bash", output="log line\n" * 100 + key, command="cat x")
    world.write("AGENTS.md", "rule\n" * 1000 + key + "\nrule" * 2500)
    world.ask("plan", key)
    assert "KEYBODY" not in world.asked[0]


def test_the_follow_up_ends_the_review(world):
    world.answers("change", {"problem": "p", "check": "c"})
    world.write("one.ts", "x\n" * 20)
    first, second = world.ask("done").stdout, world.ask("done").stdout
    assert "ask `done` once more" in first
    assert "ask `done` once more" not in second and "Do not ask about this again" in second


def test_git_trouble_has_a_cause_and_is_in_the_summary(world):
    world.git("config", "filter.gone.clean", "no-such-program")
    world.git("config", "filter.gone.required", "true")
    world.run("--on")
    world.write(".gitattributes", "*.big filter=gone\n")
    world.write("x.big", "x\n")
    run = world.ask("done")
    assert run.returncode == 1 and "cause=git-failed" in run.stdout and "x.big" in run.stdout
    assert world.asked == [] and "Traceback" not in run.stderr
    (world.project / "x.big").unlink()
    assert "done: not reviewed (git-failed)" in world.run("--summary").stdout


def test_a_moved_project_has_a_cause(world):
    world.run("--on")
    world.project.rename(world.root / "moved")
    run = world.ask("done", cwd=world.root / "moved")
    assert "cause=git-failed" in run.stdout and "Traceback" not in run.stderr


def test_a_lost_snapshot_falls_back_to_the_start(world):
    world.write("one.ts", "PART1\n" * 20)
    world.ask("done")
    world.git("gc", "-q", "--prune=now")
    world.write("two.ts", "PART2\n" * 20)
    run = world.ask("done")
    assert "status=done" in run.stdout, run.stdout + run.stderr
    assert "+PART1" in world.asked[1] and "+PART2" in world.asked[1] and "since the start" in world.asked[1]
    assert world.run("--summary").returncode == 0


def test_a_nested_repository_is_named_and_never_skipped(world):
    world.write("one.ts", "x\n" * 20)
    world.ask("done")
    (world.project / "app").mkdir()
    subprocess.run(["git", "init", "-q"], cwd=world.project / "app", check=True)
    world.write("app/in.ts", "x\n")
    assert "status=done" in world.ask("done").stdout
    assert "Not shown, a repository of its own: app" in world.asked[1]


def test_many_new_files_do_not_flood_the_input(world):
    (world.project / "node_modules").mkdir()
    for i in range(3000):
        world.write(f"node_modules/package-with-a-long-name-{i}.js", "y\n" * 30)
    world.run("--on")
    world.ask("plan")
    assert len(world.asked[0]) < 80_000


def test_a_foreman_is_told_not_to_stop_the_job(world):
    world.fails("API Error: 529")
    assert "foreman" in world.ask("stuck").stdout


def test_a_nearly_used_plan_limit_reaches_the_report(world):
    warning = {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed_warning", "utilization": 0.79}}
    world.reply.write_text(json.dumps(warning) + "\n" + world.reply.read_text(encoding="utf-8"), encoding="utf-8")
    assert "Tell the user: a limit of the Claude plan" in world.ask("plan").stdout
    assert "a limit of the Claude plan is nearly used up (79% used)" in world.run("--summary").stdout


def cmd_session(world, session_id="s1"):
    """Command Code in the middle of a turn: the history ends at the last finished step."""
    from test_find_session import pad
    env = {k: v for k, v in os.environ.items() if k not in ("OPENCODE_SESSION_ID", "VIBE_SESSION")}
    env.update(HOME=str(world.root / "home"), **pad(session_id))

    def run(*more, question=""):
        return subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "advise.py"), *more, "--config", "none", "--records",
             str(world.root / "records"), "--claude", str(world.claude)],
            input=question, capture_output=True, text=True, encoding="utf-8", cwd=world.project, env=env)

    return run


def stamp(seconds=0):
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def test_cmd_add_5_works_in_the_first_step_of_the_turn_and_only_once(world):
    from test_find_session import cmd_line, text, write_cmd, write_turns
    home, run = world.root / "home", cmd_session(world)
    first, second = (stamp(-60), "/claude-advisor go"), None
    write_turns(home, "s1", first)
    assert "advisor on, 0/5 used" in run("--on").stdout
    said = cmd_line("user", text("/claude-advisor go"), at=stamp(-50))
    write_cmd(home, world.project, "s1", said)
    assert "calls=1/5" in run("--point", "plan", question="x").stdout
    assert "raise-needs-user" in run("--limit", "+5").stdout
    second = (stamp(), "add 5")
    write_turns(home, "s1", first, second)
    assert "raise-needs-user" not in run("--limit", "+5").stdout
    write_cmd(home, world.project, "s1", said, cmd_line("user", text("add 5"), at=stamp(1)))
    assert "raise-needs-user" in run("--limit", "+5").stdout


def test_cmd_new_session_does_not_take_over_the_old_one(world):
    from test_find_session import cmd_line, text, write_cmd, write_turns
    home = world.root / "home"
    write_cmd(home, world.project, "s1", cmd_line("user", text("/claude-advisor OLDWISH")))
    cmd_session(world)("--on")
    cmd_session(world)("--point", "plan", question="x")
    write_turns(home, "s2", (stamp(), "/claude-advisor NEWWISH"))
    run = cmd_session(world, "s2")
    assert "0/5 used" in run("--on").stdout
    run("--point", "plan", question="y")
    assert "NEWWISH" in world.asked[1] and "OLDWISH" not in world.asked[1]


def test_cmd_name_far_into_a_long_message(world):
    """The noted turn is cut at 120 characters, so the name is seen only once the step is saved."""
    from test_find_session import cmd_line, text, write_cmd, write_turns
    home, run = world.root / "home", cmd_session(world)
    long = "Build the shop. " * 10 + "Use claude-advisor."
    write_turns(home, "s1", (stamp(-60), long[:120]))
    assert "advisor on" in run("--on", "--limit", "7").stdout
    world.write("b.ts", "NEWFILE\n")
    write_cmd(home, world.project, "s1", cmd_line("user", text(long), at=stamp(-50)))
    asked = run("--point", "done", question="x").stdout
    assert "calls=1/7" in asked and "+NEWFILE" in world.asked[0]


def test_cmd_without_the_name_is_not_turned_on(world):
    from test_find_session import cmd_line, text, write_cmd
    write_cmd(world.root / "home", world.project, "s1", cmd_line("user", text("build it")))
    run = cmd_session(world)
    run("--on")
    assert "cause=not-turned-on" in run("--point", "plan", question="x").stdout and world.asked == []
