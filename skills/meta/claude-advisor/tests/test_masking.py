import json

import pytest

from history import Step
from masking import mask_step

ANTHROPIC, GITHUB = "sk-ant-" + "a1" * 15, "ghp_" + "b2" * 20


def masked(**values):
    return mask_step(Step("call", at=1, name="write", **values), {})


@pytest.mark.parametrize("data, secret", [
    ({"content": f"keys\n{ANTHROPIC}\n{GITHUB}"}, ANTHROPIC),
    ({"content": f"keys\n{ANTHROPIC}\n{GITHUB}"}, GITHUB),
    ({"command": 'export DB_PASSWORD="hunter2secret99"'}, "hunter2secret99"),
    ({"password": "hunter2secret99"}, "hunter2secret99"),
    ({"edits": [{"db": {"api_key": "hunter2secret99"}}]}, "hunter2secret99"),
])
def test_a_secret_in_a_calls_input(data, secret):
    step = masked(input=json.dumps(data))
    assert secret not in step.input and "[REDACTED:" in step.input
    json.loads(step.input)


def test_ordinary_input_is_unchanged():
    data = json.dumps({"path": "src/ร้าน.ts", "count": 3, "ok": True, "content": "a\nb"}, ensure_ascii=False)
    assert masked(input=data).input == data


@pytest.mark.parametrize("path", [".env", "api/.env.local", "/x/server.pem", "a.key", ".envrc"])
def test_the_content_of_a_secret_file_is_left_out(path):
    step = masked(input=json.dumps({"path": path, "content": "plain words"}), output="other words")
    assert path in step.input and "plain words" not in step.input and "other words" not in step.output


def test_input_that_is_not_json_is_masked_as_text():
    assert ANTHROPIC not in masked(input=f"x {ANTHROPIC}").input


def test_user_text_and_output_are_masked():
    assert ANTHROPIC not in mask_step(Step("user", at=1, text=f"use {ANTHROPIC}"), {}).text
    assert ANTHROPIC not in masked(output=f"\n{ANTHROPIC}").output
