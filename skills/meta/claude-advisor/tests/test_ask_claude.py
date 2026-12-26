import json
import os
import time

import pytest

from ask_claude import ask, clean_env, command

INIT = {"type": "system", "subtype": "init", "tools": ["Glob", "Grep", "Read", "StructuredOutput"]}
POINT = {"problem": "p", "check": "c", "file": "a.ts", "line": 3}


def assistant(model="claude-opus-5-6"):
    return {"type": "assistant", "message": {"model": model, "content": []}}


def result(**more):
    return {"type": "result", "subtype": "success", "is_error": False, "result": "{}",
            "structured_output": {"verdict": "change", "points": [POINT]}, "total_cost_usd": 0.4,
            "usage": {"input_tokens": 9, "output_tokens": 5}, **more}


def failed(text):
    return result(is_error=True, result=text, structured_output=None)


@pytest.fixture
def claude(program, tmp_path):
    def make(*events, exit=0):
        text = "\n".join(e if isinstance(e, str) else json.dumps(e) for e in events)
        return str(program("claude", f"""
            seen = {{"stdin": sys.stdin.read(), "cwd": os.getcwd(), "env": sorted(os.environ), "args": sys.argv[1:]}}
            open({str(tmp_path / "seen.json")!r}, "w").write(json.dumps(seen))
            print({text!r})
            sys.exit({exit})
        """))
    return make


def run(claude_path, tmp_path, model="opus", **more):
    return ask("the input", tmp_path, model, "high", claude=claude_path, **more)


def test_clean_env_keeps_only_two_of_the_providers_variables():
    kept = {"CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "HOME", "PATH"}
    gone = {"ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "CLAUDECODE", "CLAUDE_CODE_USE_BEDROCK"}
    assert set(clean_env({name: "x" for name in kept | gone})) == kept


def test_command_is_exact():
    args = command("claude", "opus", "high")
    settings = json.loads(args.pop(args.index("--settings") + 1))
    schema = json.loads(args.pop(args.index("--json-schema") + 1))
    assert args == ["claude", "-p", "--restricted", "--strict-mcp-config", "--tools", "Read,Grep,Glob", "--settings",
                    "--permission-prompts", "none", "--no-session-persistence", "--output-format", "stream-json",
                    "--verbose", "--json-schema", "--model", "opus", "--effort", "high"]
    assert settings == {"permissions": {"deny": ["Read(**/.env)", "Read(**/.env.*)", "Read(**/*.pem)", "Read(**/*.key)"]}}
    assert schema["properties"]["verdict"]["enum"] == ["go", "change", "stop"]
    assert schema["properties"]["points"]["maxItems"] == 5
    assert schema["required"] == ["verdict", "points"]


def test_done(claude, tmp_path):
    answer = run(claude(INIT, assistant(), result()), tmp_path)
    assert (answer.status, answer.exit, answer.cause, answer.verdict) == ("done", 0, "", "change")
    assert answer.points == (POINT,) and answer.model == "claude-opus-5-6" and answer.cost == 0.4
    assert answer.tokens["output_tokens"] == 5
    seen = json.loads((tmp_path / "seen.json").read_text())
    assert seen["stdin"] == "the input" and os.path.samefile(seen["cwd"], tmp_path)


@pytest.mark.parametrize("wanted, answered, status", [
    ("opus", "deepseek-flash", "failed"), ("opus", "claude-sonnet-5-6", "failed"), ("opus", "opus-by-other", "failed"),
    ("claude-opus-5-6", "claude-opus-5-6", "done"), ("claude-opus-5-5", "claude-opus-5-6", "failed"),
])
def test_only_the_model_of_the_tier_counts(claude, tmp_path, wanted, answered, status):
    answer = run(claude(INIT, assistant(answered), result()), tmp_path, model=wanted)
    assert answer.status == status
    if status == "failed":
        assert (answer.cause, answer.points, answer.verdict) == ("wrong-model", (), "")


def test_an_answer_without_a_named_model_is_not_trusted(claude, tmp_path):
    assert run(claude(INIT, result()), tmp_path).cause == "wrong-model"


def test_unexpected_tool(claude, tmp_path):
    bad = {**INIT, "tools": ["Read", "Bash"]}
    assert run(claude(bad, assistant(), result()), tmp_path).cause == "wrong-tools"
    fine = {**INIT, "tools": [*INIT["tools"], "DeferredToolPlaceholder"]}
    assert run(claude(fine, assistant(), result()), tmp_path).status == "done"


@pytest.mark.parametrize("text, cause, note", [
    ("You've hit your session limit · resets 3:45pm", "usage-limit", "3:45pm"),
    ("You've hit your Opus limit · resets 3:45pm", "usage-limit", "3:45pm"),
    ("Not logged in · Please run /login", "not-logged-in", "login"),
    ("API Error: 529 overloaded", "no-answer", "529"),
])
def test_an_error_has_a_cause_and_its_text(claude, tmp_path, text, cause, note):
    # Claude Code reports its own errors as an answer from the model "<synthetic>".
    answer = run(claude(INIT, assistant("<synthetic>"), failed(text), exit=1), tmp_path)
    assert (answer.status, answer.exit, answer.cause) == ("failed", 1, cause) and note in answer.note


def test_claude_not_found(tmp_path):
    answer = run(str(tmp_path / "none"), tmp_path)
    assert (answer.status, answer.cause) == ("failed", "claude-not-found")


@pytest.mark.parametrize("events", [["error: unknown option"], [INIT, '{"type": "resu'], [], ["[1]", "3"],
                                    [INIT, assistant(), result(structured_output=None)]])
def test_no_usable_answer(claude, tmp_path, events):
    answer = run(claude(*events), tmp_path)
    assert (answer.status, answer.cause) == ("failed", "no-answer")


def test_limit_warning_is_noted(claude, tmp_path):
    warning = {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed_warning", "utilization": 0.9}}
    assert "90%" in run(claude(INIT, warning, assistant(), result()), tmp_path).note
    allowed = {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed"}}
    assert run(claude(INIT, allowed, assistant(), result()), tmp_path).note == ""


def test_timeout_stops_the_child_too(program, tmp_path):
    pid = tmp_path / "pid"
    path = program("claude", f"""
        child = subprocess.Popen(["sleep", "60"])
        open({str(pid)!r}, "w").write(str(child.pid))
        time.sleep(60)
    """)
    started = time.monotonic()
    answer = run(str(path), tmp_path, timeout=2)
    assert (answer.status, answer.cause) == ("timeout", "") and time.monotonic() - started < 20
    for _ in range(50):
        try:
            os.kill(int(pid.read_text()), 0)
        except ProcessLookupError:
            return
        time.sleep(0.1)
    pytest.fail("the child still runs")
