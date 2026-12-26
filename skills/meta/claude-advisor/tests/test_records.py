import pytest

from history import Limits
from records import Config, ConfigError, Records, load_config, write_default_config


def test_without_a_file_the_defaults_hold(tmp_path):
    config = load_config(tmp_path / "none.toml")
    assert config == Config()
    assert config.tiers == {"quick": ("opus", "medium"), "standard": ("opus", "high"), "deep": ("opus", "xhigh")}


def test_a_file_changes_only_what_it_names(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('max_calls = 8\ndeep_paths = ["auth"]\n[tiers.quick]\neffort = "low"\n[sizes]\nhistory = 50000\n')
    config = load_config(path)
    assert (config.max_calls, config.max_deep, config.deep_paths) == (8, 1, ("auth",))
    assert config.tiers["quick"] == ("opus", "low") and config.tiers["deep"] == ("opus", "xhigh")
    assert config.limits == Limits(history=50_000) and config.diff == 60_000


@pytest.mark.parametrize("text, named", [
    ("max_cals = 8", "max_cals"), ("[tiers.fast]\nmodel = 'opus'", "fast"), ("[sizes]\nhistroy = 1", "histroy"),
    ("max_calls = 'x'", "max_calls"), ("max_calls = ", "config.toml"), ("tiers = 3", "tiers"),
])
def test_a_mistake_in_the_file_is_named(tmp_path, text, named):
    path = tmp_path / "config.toml"
    path.write_text(text)
    with pytest.raises(ConfigError, match=named):
        load_config(path)


def test_setup_writes_the_defaults_and_never_overwrites(tmp_path):
    path = tmp_path / "a" / "config.toml"
    assert write_default_config(path) is True
    assert load_config(path) == Config()
    path.write_text("max_calls = 9\n")
    assert write_default_config(path) is False
    assert load_config(path).max_calls == 9


def test_records_come_back_in_order_with_their_time(tmp_path):
    records = Records(tmp_path, "ses_1")
    assert records.all() == []
    records.add("on", tree="t")
    records.add("call", point="plan")
    assert [r["kind"] for r in Records(tmp_path, "ses_1").all()] == ["on", "call"]
    assert records.all()[0]["at"] > 1_700_000_000_000


def test_a_broken_last_line_is_skipped_and_the_next_record_survives(tmp_path):
    records = Records(tmp_path, "ses_1")
    records.add("on")
    with open(tmp_path / "ses_1" / "log.jsonl", "a") as log:
        log.write('{"kind": "ca')
    records.add("call")
    assert [r["kind"] for r in records.all()] == ["on", "call"]


def test_advice_files_are_numbered(tmp_path):
    records = Records(tmp_path, "ses_1")
    first, second = records.save_advice("one"), records.save_advice("two")
    assert (first.name, second.name) == ("001.md", "002.md") and second.read_text() == "two"


def test_a_session_id_cannot_leave_the_folder(tmp_path):
    with pytest.raises(ValueError):
        Records(tmp_path, "../x")
