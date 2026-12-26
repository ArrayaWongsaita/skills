import json
import os
from pathlib import Path

import pytest

import find_session
from history import HistoryError
from read_cmd import read as read_cmd
from read_vibe import read as read_vibe


def cmd_line(role, *content, source="user", at="2026-12-27T01:00:00.000Z"):
    return {"type": "message", "id": "m", "timestamp": at, "message": {"role": role, "content": list(content),
                                                                       "meta": {"source": source}}}


def text(value):
    return {"type": "text", "text": value}


def write_cmd(home, project, session_id, *lines, age=0):
    folder = home / ".commandcode" / "projects" / "slug"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{session_id}.jsonl"
    head = {"type": "session", "version": 1, "id": session_id, "cwd": str(project)}
    path.write_text("".join(json.dumps(line) + "\n" for line in (head, *lines)), encoding="utf-8")
    os.utime(path, (2_000_000_000 - age,) * 2)
    return path


def message(role, value, at):
    return {"type": "message", "id": f"message-{at}", "role": role, "createdAt": at, "content": [text(value)]}


def effect(number, command, stdout, at, status="completed"):
    state = {"output": {"content": [], "structured_content": {"returncode": 0, "stdout": stdout, "stderr": ""}}}
    if status != "completed":
        state = {"status": "running", "outputText": ""}
    return {"type": "effect", "id": f"effect-{number}", "createdAt": at, "generationStatus": status,
            "detail": {"kind": "tool", "toolName": "file_system.bash", "input": {"command": command}}, "state": state}


def write_vibe(home, project, session_id, saved=(), journals=((),), parent=None, age=0):
    """`saved` are entries already moved to a chunk; `journals` are the journal files after it."""
    folder = home / "logs" / "session" / "unified" / session_id
    for name in ("journal", "chunks", "generations/0001"):
        (folder / name).mkdir(parents=True, exist_ok=True)
    (folder / "meta.json").write_text(json.dumps({"session_id": session_id, "parent_session_id": parent,
                                                  "environment": {"working_directory": str(project)}}))
    (folder / "chunks" / "aa.json").write_text(json.dumps(list(saved)))
    (folder / "generations" / "0001" / "manifest.json").write_text(json.dumps({"projection_state": {"chunks": ["aa"]}}))
    (folder / "CURRENT").write_text(json.dumps({"generation": "0001"}))
    for number, deltas in enumerate(journals, start=2):
        path = folder / "journal" / f"{number:016}.jsonl"
        path.write_text("".join(json.dumps({"type": "projection_delta", "payload": {"delta": [d]}}) + "\n" for d in deltas))
        os.utime(path, (2_000_000_000 - age,) * 2)
    return folder


def append(entry):
    return {"op": "append_entry", "entry": entry}


def replace(entry):
    return {"op": "replace_entry", "id": entry["id"], "entry": entry}


@pytest.fixture
def places(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    return project, tmp_path / "home", tmp_path / "records"


def find(places, **environ):
    project, home, records = places
    return find_session.find({"HOME": str(home), **environ}, project, records)


def test_cmd_history(places):
    project, home, _ = places
    session = read_cmd(write_cmd(home, project, "s1", cmd_line("user", text("/claude-advisor go")),
        cmd_line("assistant", {"type": "thinking", "thinking": "SECRET THOUGHT"}, text("On it."),
                 {"type": "tool_use", "id": "t1", "name": "shell_command", "input": {"command": "ls"}}),
        cmd_line("user", {"type": "tool_result", "tool_use_id": "t1", "content": [text("a.ts")]}, source="tool"),
        {"type": "compaction", "summary": "claude-advisor"}))
    assert [(s.kind, s.text or s.name, s.output) for s in session.steps] == [
        ("user", "/claude-advisor go", ""), ("text", "On it.", ""), ("call", "shell_command", "a.ts")]
    assert session.id == "s1" and session.steps[0].at == 1_798_333_200_000
    assert "SECRET THOUGHT" not in repr(session)


def test_cmd_tool_result_with_text_is_not_the_user(places):
    project, home, _ = places
    session = read_cmd(write_cmd(home, project, "s1", cmd_line("user", text("claude-advisor"), source="tool")))
    assert session.steps == ()


def test_cmd_failed_tool_and_plain_text_result(places):
    project, home, _ = places
    session = read_cmd(write_cmd(home, project, "s1",
        cmd_line("assistant", {"type": "tool_use", "id": "t1", "name": "x", "input": {}}),
        cmd_line("user", {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "no such file"}, source="tool")))
    assert session.steps[0].output == "ERROR: no such file"


def test_half_written_last_line_is_ignored(places):
    project, home, _ = places
    path = write_cmd(home, project, "s1", cmd_line("user", text("hi")))
    with open(path, "a") as file:
        file.write('{"type": "mess')
    assert len(read_cmd(path).steps) == 1


def test_vibe_history_comes_from_chunks_and_then_the_journals(places):
    project, home, _ = places
    folder = write_vibe(home, project, "v1",
        saved=[message("user", "/claude-advisor go", 1), effect(1, "ls", "OLD", 2, status="in_progress")],
        journals=[[replace(effect(1, "ls", "a.ts", 2)), {"op": "set_envelope", "state": {}}],
                  [append({"type": "reasoning", "id": "r", "createdAt": 3, "text": "SECRET THOUGHT"}),
                   append(message("assistant", "Done.", 4))]])
    session = read_vibe(folder)
    assert [(s.kind, s.text or s.name, s.output) for s in session.steps] == [
        ("user", "/claude-advisor go", ""), ("call", "bash", "a.ts"), ("text", "Done.", "")]
    assert session.id == "v1" and session.started_by_agent is False
    assert "SECRET THOUGHT" not in repr(session)


def test_vibe_failed_call_shows_its_errors(places):
    project, home, _ = places
    entry = effect(1, "x", "", 1)
    entry["state"]["output"]["structured_content"] = {"returncode": 2, "stdout": "out", "stderr": "bad"}
    session = read_vibe(write_vibe(home, project, "v1", saved=[entry]))
    assert session.steps[0].output == "ERROR: exit 2\nout\nbad"


def test_vibe_parent_session_means_started_by_agent(places):
    project, home, _ = places
    assert read_vibe(write_vibe(home, project, "v1", parent="v0")).started_by_agent is True


def test_the_marker_finds_the_session(places):
    project, home, records = places
    marker = find_session.remember(records, project, {"limit": None})
    write_cmd(home, project, "s1", cmd_line("user", text("/claude-advisor")), cmd_line("user", text(marker), source="tool"))
    session, start = find(places)
    assert session.id == "s1" and start["limit"] is None


def test_an_older_session_with_a_marker_does_not_unlock_a_newer_one(places):
    project, home, records = places
    marker = find_session.remember(records, project, {})
    write_cmd(home, project, "old", cmd_line("user", text(marker), source="tool"), age=100)
    write_cmd(home, project, "new", cmd_line("user", text("hi")))
    with pytest.raises(HistoryError, match="--on"):
        find(places)


def test_two_turned_on_sessions_keep_their_own_start(places):
    project, home, records = places
    first = find_session.remember(records, project, {"tree": "one"})
    second = find_session.remember(records, project, {"tree": "two"})
    write_cmd(home, project, "s1", cmd_line("user", text(first), source="tool"), age=100)
    write_cmd(home, project, "s2", cmd_line("user", text(second), source="tool"))
    assert find(places)[1]["tree"] == "two"
    write_cmd(home, project, "s1", cmd_line("user", text(first), source="tool"), age=-100)
    assert find(places)[1]["tree"] == "one"


def test_a_session_of_another_project_is_never_taken(places, tmp_path):
    project, home, records = places
    marker = find_session.remember(records, project, {})
    write_cmd(home, tmp_path / "other", "s1", cmd_line("user", text(marker), source="tool"))
    with pytest.raises(HistoryError):
        find(places)


def test_vibe_is_searched_when_vibe_runs_the_command(places):
    project, home, records = places
    marker = find_session.remember(records, project, {})
    write_vibe(home / ".vibe", project, "v1", saved=[effect(1, "x", marker, 1)])
    assert find(places, VIBE_SESSION="1")[0].id == "v1"
    write_vibe(home / "elsewhere", project, "v2", saved=[effect(1, "x", marker, 1)])
    assert find(places, VIBE_SESSION="1", VIBE_HOME=str(home / "elsewhere"))[0].id == "v2"


def test_an_agent_inside_another_agent_gets_no_session(places):
    with pytest.raises(HistoryError, match="another agent"):
        find(places, VIBE_SESSION="1", OPENCODE_SESSION_ID="ses_1")


def test_no_history_at_all(places):
    with pytest.raises(HistoryError):
        find(places)


# Command Code names its session in the path of its scratch folder


def pad(session_id):
    return {"COMMANDCODE_SCRATCHPAD": f"/tmp/commandcode-501/-project/{session_id}/scratchpad"}


def write_turns(home, session_id, *turns):
    """The turns Command Code notes when they start: (time, first 120 characters of the user's message)."""
    folder = home / ".commandcode" / "projects" / "slug"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{session_id}.checkpoints.jsonl").write_text(
        "".join(json.dumps({"id": "c", "turnNumber": n, "createdAt": at, "prompt": prompt}) + "\n"
                for n, (at, prompt) in enumerate(turns, start=1)))


def test_cmd_finds_its_own_session_while_a_worker_writes(places):
    project, home, _ = places
    write_cmd(home, project, "lead", cmd_line("user", text("/claude-advisor go")), age=60)
    write_cmd(home, project, "worker", cmd_line("user", text("do unit 1")))
    assert find(places, **pad("lead"))[0].id == "lead"
    assert find(places, **pad("worker"))[0].id == "worker"


def test_cmd_first_step_has_only_the_noted_turn(places):
    _, home, _ = places
    write_turns(home, "s1", ("2026-12-27T01:00:00.000Z", "/claude-advisor go"))
    session, _ = find(places, **pad("s1"))
    assert session.id == "s1" and [(s.kind, s.text, s.at) for s in session.steps] == [
        ("user", "/claude-advisor go", 1_798_333_200_000)]


def test_cmd_message_keeps_the_time_its_turn_began(places):
    """Saved later than it was written, it would look like a second message and allow a second raise."""
    project, home, _ = places
    write_turns(home, "s1", ("2026-12-27T01:00:00.000Z", "one"), ("2026-12-27T01:10:00.000Z", "add 5"))
    path = write_cmd(home, project, "s1", cmd_line("user", text("one, the whole text"), at="2026-12-27T01:00:09.000Z"),
                     cmd_line("user", text("typed later"), source="followup", at="2026-12-27T01:05:00.000Z"))
    start = 1_798_333_200_000
    assert [(s.text, s.at - start) for s in read_cmd(path).steps] == [
        ("one, the whole text", 0), ("typed later", 300_000), ("add 5", 600_000)]


def test_cmd_and_opencode_together_mean_a_worker(places):
    with pytest.raises(HistoryError, match="another agent"):
        find(places, OPENCODE_SESSION_ID="ses_1", **pad("s1"))


def test_a_named_cmd_session_that_is_not_saved(places):
    with pytest.raises(HistoryError):
        find(places, **pad("gone"))
