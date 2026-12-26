import pytest

from history import Session, Step
from records import Config
from rules import decide, is_follow_up, limit_now, may_raise, turned_on

USER = Step("user", at=1, text="use claude-advisor")


def session(*steps, by_agent=False):
    return Session("ses_1", steps, by_agent)


def call(point, verdict="go", tier="standard", at=10, status="done", follow_up=False):
    return {"kind": "call", "at": at, "point": point, "verdict": verdict, "tier": tier, "status": status,
            "follow_up": follow_up}


def ask(point, records=(), steps=(USER,), config=Config(), changed=("src/a.ts",), lines=50, tier=None):
    return decide(point, tier, session(*steps), list(records), config, changed and list(changed), lines)


@pytest.mark.parametrize("step, expected", [
    (Step("user", at=1, text="x", skills=("claude-advisor",)), True),
    (Step("user", at=1, text="Load the skill claude-advisor"), True),
    (Step("text", at=1, text="I could use claude-advisor"), False),
    (Step("user", at=1, text="fix the bug", skills=("other",)), False),
])
def test_only_a_user_message_turns_it_on(step, expected):
    assert turned_on(session(step)) is expected


def test_a_session_started_by_an_agent_is_never_on():
    assert turned_on(session(USER, by_agent=True)) is False


def test_limit_is_the_default_or_the_last_one_set():
    assert limit_now([], Config()) == 5
    assert limit_now([{"kind": "limit", "at": 1, "limit": 12}, {"kind": "limit", "at": 2, "limit": 17}], Config()) == 17


def test_raise_is_free_before_the_first_call_and_needs_a_newer_user_message_after():
    assert may_raise(session(USER), [])
    assert not may_raise(session(USER), [call("plan", at=10)])
    assert may_raise(session(USER, Step("user", at=11, text="5 more")), [call("plan", at=10)])


def test_one_raise_for_each_user_message():
    steps = (USER, Step("user", at=11, text="5 more"))
    assert not may_raise(session(*steps), [call("plan", at=10), {"kind": "limit", "at": 12, "limit": 10}])


@pytest.mark.parametrize("point", ["plan", "done", "stuck"])
def test_a_first_consult_is_standard(point):
    assert (ask(point).action, ask(point).tier) == ("ask", "standard")


@pytest.mark.parametrize("point, tier", [("plan", "quick"), ("done", "quick"), ("stuck", "deep")])
def test_a_follow_up_after_change(point, tier):
    records = [call(point, "change")]
    assert is_follow_up(point, session(USER), records)
    assert ask(point, records).tier == tier


@pytest.mark.parametrize("point", ["plan", "done", "stuck"])
def test_a_review_gets_one_follow_up(point):
    assert ask(point, [call(point, "change"), call(point, "change", at=20, follow_up=True)]).tier == "standard"


def test_a_new_user_message_starts_a_new_review():
    assert ask("done", [call("done", "change")], steps=(USER, Step("user", at=11, text="next task"))).tier == "standard"


def test_a_failed_follow_up_can_be_asked_again():
    assert ask("done", [call("done", "change"), call("done", "", at=20, status="failed", follow_up=True)]).tier == "quick"


def test_deep_is_used_once():
    records = [call("stuck", "change", tier="deep", at=5, follow_up=True), call("stuck", "change")]
    assert ask("stuck", records).tier == "standard"
    assert ask("plan", records, tier="deep").tier == "standard"


@pytest.mark.parametrize("path, tier", [("src/auth/login.ts", "deep"), ("src/authors.ts", "standard")])
def test_done_on_a_deep_path(path, tier):
    assert ask("done", config=Config(deep_paths=("auth",)), changed=(path,)).tier == tier


def test_small_edits_after_go_are_skipped():
    after_go = [call("done", "go")]
    assert ask("done", after_go, lines=9).action == "skip"
    assert ask("done", after_go, lines=10).action == "ask"
    assert ask("done", after_go, lines=9, tier="standard").action == "ask"
    assert ask("done", after_go, lines=None, changed=None).action == "ask"
    assert ask("done", after_go, lines=9, config=Config(deep_paths=("a.ts",))).action == "ask"


def test_the_first_review_and_a_follow_up_are_never_skipped():
    assert ask("done", lines=1).action == "ask"
    assert ask("done", [call("done", "change")], lines=1).action == "ask"


def test_the_last_consult_is_kept_for_done():
    four = [call("plan", at=i) for i in range(4)]
    assert [(ask(p, four).action, ask(p, four).cause) for p in ("plan", "stuck")] == [("refuse", "limit")] * 2
    assert ask("done", four).action == "ask"
    assert ask("done", [*four, call("plan", at=9)]).cause == "limit"


def test_limit_zero_refuses_everything():
    off = [call("done", "go"), {"kind": "limit", "at": 11, "limit": 0}]
    assert ask("done", off, lines=1).cause == "limit"


def test_failed_calls_are_not_counted():
    assert ask("plan", [call("plan", "", at=i, status="failed") for i in range(9)]).action == "ask"


def test_off_holds_until_the_user_writes_again():
    off = [{"kind": "limit", "at": 5, "limit": 0}]
    assert not may_raise(session(USER), off)
    assert may_raise(session(USER, Step("user", at=6, text="on again")), off)
