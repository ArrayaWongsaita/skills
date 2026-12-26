import pytest

from history import HistoryError, Limits, Step, cut_middle, render
from read_opencode import read


def user(text, at=1, **more):
    return {"type": "user", "id": "m", "text": text, "files": [], "time": {"created": at}, **more}


def assistant(*content, at=2):
    return {"type": "assistant", "id": "m", "content": list(content), "time": {"created": at}}


def tool(name="read", status="completed", **state):
    return {"type": "tool", "id": "c", "name": name, "state": {"status": status, "input": {"path": "a.ts"}, **state}}


def export(*messages, **info):
    return {"info": {"id": "ses_1", **info}, "messages": list(messages)}


def test_reads_user_text_and_calls_without_reasoning(fake_opencode):
    session = read("ses_1", str(fake_opencode(export(
        user("fix it", at=5),
        assistant({"type": "reasoning", "text": "secret thought"}, {"type": "text", "text": "On it."},
                  tool(content=[{"type": "text", "text": "line 1"}, {"type": "text", "text": "line 2"}]), at=6)))))
    assert session.id == "ses_1"
    assert [s.kind for s in session.steps] == ["user", "text", "call"]
    assert [s.at for s in session.steps] == [5, 6, 6]
    call = session.steps[2]
    assert (call.name, call.input, call.output) == ("read", '{"path": "a.ts"}', "line 1\nline 2")
    assert "secret thought" not in repr(session)


def test_failed_call_keeps_its_error(fake_opencode):
    call = tool(status="error", error={"type": "tool.execution", "message": "no such file"})
    assert read("ses_1", str(fake_opencode(export(assistant(call))))).steps[0].output == "ERROR: no such file"


def test_running_call_has_empty_output(fake_opencode):
    assert read("ses_1", str(fake_opencode(export(assistant(tool(status="running")))))).steps[0].output == ""


def test_loaded_skill_and_parent_are_read(fake_opencode):
    session = read("ses_1", str(fake_opencode(export(user("x", skills=[{"id": "claude-advisor"}]), parentID="ses_0"))))
    assert session.steps[0].skills == ("claude-advisor",)
    assert session.started_by_agent is True
    assert read("ses_1", str(fake_opencode(export(user("x"))))).started_by_agent is False


def test_synthetic_message_is_not_the_user(fake_opencode):
    message = {"type": "synthetic", "id": "m", "text": "claude-advisor", "time": {"created": 1}}
    assert read("ses_1", str(fake_opencode(export(message)))).steps == ()


@pytest.mark.parametrize("body", ["sys.exit(1)", "print('Session not found')", "print('[]')"])
def test_failed_export_raises_history_error(program, body):
    with pytest.raises(HistoryError):
        read("ses_1", str(program("broken", body)))


def test_missing_opencode_raises_history_error(tmp_path):
    with pytest.raises(HistoryError):
        read("ses_1", str(tmp_path / "none"))


def test_cut_middle_keeps_both_ends():
    result = cut_middle("a" * 50 + "b" * 50, 20)
    assert result[0] == "a" and result[-1] == "b" and "80" in result
    assert cut_middle("short", 20) == "short"


def calls(count, output="o" * 100):
    return [Step("call", at=i, name=f"tool{i}", input='{"n": 1}', output=output) for i in range(count)]


def test_calls_before_since_are_one_line():
    text = render(calls(2), since=1, limits=Limits())
    assert "tool0" in text and text.count("o" * 100) == 1


def test_calls_are_cut_to_their_limits():
    step = Step("call", at=1, name="bash", input="i" * 5000, output="x" * 5000)
    text = render([step], since=0, limits=Limits())
    assert text.count("i") < 900 and text.count("x") < 1600


def test_over_the_limit_oldest_calls_shrink_first_and_no_step_is_lost():
    text = render(calls(10), since=0, limits=Limits(history=900))
    assert all(f"tool{i}" in text for i in range(10))
    assert "o" * 100 in text.split("tool9")[1]
    assert "o" * 100 not in text.split("tool0")[1].split("tool1")[0]
    assert len(text) <= 900


def test_when_one_line_each_does_not_fit_the_input_says_how_many_are_missing():
    steps = [Step("user", at=0, text="first wish"), *calls(200), Step("user", at=999, text="last wish")]
    text = render(steps, since=0, limits=Limits(history=1000))
    assert "earlier steps left out" in text
    assert "first wish" in text and "last wish" in text and "tool199" in text
    assert len(text) <= 1000


def test_long_user_message_is_cut_in_the_middle():
    text = render([Step("user", at=1, text="s" + "x" * 30_000 + "e")], since=0, limits=Limits())
    assert len(text) < 10_200
