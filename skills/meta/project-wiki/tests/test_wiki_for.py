"""`for`: what the wiki says about the work and the files somebody is about to touch."""
import os

import pytest

from conftest import heads

PAY = "wiki/payment.md\n  Rules\n  - Never floats.\n"
NOTHING = "nothing in wiki/ about this\n"
MORE = "These lines fit best. {} more on these pages fit less or not at all: for more about one thing, ask again with its words.\n"
NAMED = "Not shown, and maybe about this too:\n"


@pytest.fixture
def shop(project):
    """Three pages about three folders. The one about customers has a rule that work on the other two can break."""
    project.write("src/stock.ts", "x\n")
    project.write("lib/customer.ts", "x\n")
    project.page("payment", body="## Rules\n- Amounts are integers in satang, never floats.\n## Facts\n- The bank closes the day at 22:00.\n")
    project.page("stock", covers="[src/stock.ts]", summary="Pieces on the shelf",
                 body="## Pitfalls\n- Reserve a piece before the payment, not after it.\n## Facts\n- The warehouse counts on Mondays.\n")
    project.page("customers", covers="[lib/customer.ts]", summary="Who buys", body="""\
## Rules
- Companies pay once a year. Never charge them a single fee, fine or surcharge.
## Decisions
- One account for each e-mail address. Dropped: accounts by phone number.
""")
    project.run("checked", "payment", "stock", "customers")
    return project


# The words of the work


def test_it_prints_what_fits_the_work_also_from_a_page_about_other_files(shop):
    result = shop.run("for", "add a surcharge for late payers", "src/pay.ts")
    assert result.returncode == 0
    assert "wiki/customers.md\n  Rules\n  - Companies pay once a year. Never charge them a single fee, fine or surcharge.\n" in result.stdout
    assert "Amounts are integers" in result.stdout and "accounts by phone" not in result.stdout


def test_a_question_needs_no_files_and_the_order_does_not_matter(shop):
    question = "which e-mail address may an account have?"
    assert shop.run("for", question).stdout == (
        "wiki/customers.md\n  Decisions\n  - One account for each e-mail address. Dropped: accounts by phone number.\n" + MORE.format(1))
    assert shop.run("for", question, "src/pay.ts").stdout == shop.run("for", "src/pay.ts", question).stdout


@pytest.mark.parametrize("words", ["surcharges", "SURCHARGE", "addSurcharge", "late_surcharge", "`surcharge()`", "surcharged"])
def test_a_word_counts_in_every_form(shop, words):
    assert "Never charge them a single fee" in shop.run("for", f"the {words} of it").stdout


def test_a_number_is_a_word_too(shop):
    assert shop.run("for", "what happens at 22:00?").stdout.startswith("wiki/payment.md\n  Facts\n  - The bank closes the day at 22:00.\n")


def test_the_lines_of_a_page_stand_in_its_order_below_one_heading(project):
    project.page("payment", body="## Rules\n- A refund needs a reason.\n- Never pay a refund twice, not even a small refund.\n## Facts\n- A refund takes five days.\n")
    project.run("checked", "payment")
    assert project.run("for", "refund").stdout == (
        "wiki/payment.md\n  Rules\n  - A refund needs a reason.\n  - Never pay a refund twice, not even a small refund.\n"
        "  Facts\n  - A refund takes five days.\n")


def test_the_page_with_the_best_line_comes_first(shop):
    assert heads(shop.run("for", "reserve a piece before the payment"))[0].startswith("wiki/stock.md")
    assert heads(shop.run("for", "amounts in satang", "src/pay.ts", "src/stock.ts"))[0].startswith("wiki/payment.md")


@pytest.mark.parametrize("words", ["", "something else entirely", "with the and of it"])
def test_it_says_so_when_nothing_fits(shop, words):
    shop.write("docs/guide.md", "x\n")
    assert shop.run("for", "docs/guide.md", *([words] if words else [])).stdout.endswith(NOTHING)


def test_thai_finds_thai_although_it_has_no_spaces(project):
    project.write("lib/customer.ts", "x\n")
    project.page("customers", covers="[lib/customer.ts]", summary="ลูกค้า", body="""\
## Rules
- ลูกค้าเหมาจ่ายไม่ต้องเสียค่าฝาก เพราะจ่ายรายปีไปแล้ว
- ลูกค้าหนึ่งคนมีหนึ่งบัญชี
## Facts
- พนักงานมารับพัสดุวันละ 2 ครั้ง
""")
    project.run("checked", "customers")
    assert project.run("for", "คิดค่าฝากลูกค้าที่มารับช้า").stdout.startswith(
        "wiki/customers.md\n  Rules\n  - ลูกค้าเหมาจ่ายไม่ต้องเสียค่าฝาก เพราะจ่ายรายปีไปแล้ว\n")


HINT = "The pages have hardly any of these words. Ask again in their language, or with other words.\n"


def test_it_says_when_the_question_is_in_another_language_than_the_pages(shop):
    """A user who writes Thai, and pages in English: without the hint, the agent takes silence for an answer."""
    assert shop.run("for", "คิดค่าธรรมเนียมเมื่อจ่ายช้า").stdout == HINT + NOTHING
    result = shop.run("for", "คิดค่าธรรมเนียมเมื่อจ่ายช้าใน pay.ts", "src/pay.ts")
    assert result.stdout.startswith(HINT + "wiki/payment.md")
    assert HINT not in shop.run("for", "charge a fee when somebody pays late", "src/pay.ts").stdout


def test_a_wiki_without_pages_has_nothing_to_say(project):
    assert project.run("for", "add a refund", "src/pay.ts").stdout == NOTHING


# How much it prints


def test_it_prints_the_best_lines_up_to_the_limit(project):
    import wiki

    words = "word " * 48
    for name in ("one", "two", "three", "four"):
        project.page(name, body="## Facts\n" + f"- Refund {words}\n" * 5)
    project.page("payment", body=f"## Rules\n- Refund {words}\n## Facts\n- Never late.\n")
    project.run("checked", "one", "two", "three", "four", "payment")
    result = project.run("for", "refund")
    text, shown = result.stdout, wiki.SHOWN_WORDS // 50
    assert text.count("- Refund") == shown and text.startswith("wiki/payment.md\n  Rules\n  - Refund") and "Never late" not in text
    assert heads(result) == ["wiki/payment.md", "wiki/four.md", "wiki/one.md", "wiki/three.md"]
    assert text.endswith(MORE.format(2 + 5 * 3 - shown) + NAMED + "  wiki/two.md  Payments\n")


def test_it_names_the_pages_that_fit_and_have_no_line_among_the_best(project):
    """Up to three, the best first, and none that fits less than half as well as the best page. The rules of two pages fill the answer."""
    import wiki

    project.write("lib/bank.ts", "x\n")
    for name in ("fees", "payment"):
        project.page(name, body="## Rules\n" + f"- {'late refund ' * 5}{'word ' * 40}\n" * (wiki.SHOWN_WORDS // 100))
    for name, times in (("bank", 2), ("card", 3), ("shop", 4), ("tax", 5)):
        project.page(name, covers="[lib/bank.ts]", summary=f"The {name}", body="## Facts\n" + "- A refund is late.\n" * times)
    project.page("stock", covers="[lib/bank.ts]", summary="The shelf", body="## Facts\n- Late pieces are counted on Mondays.\n")
    project.run("checked", "fees", "payment", "bank", "card", "shop", "tax", "stock")
    result = project.run("for", "late refund")
    assert heads(result) == ["wiki/fees.md", "wiki/payment.md"]
    assert result.stdout.endswith("\n" + NAMED + "  wiki/tax.md  The tax\n  wiki/shop.md  The shop\n  wiki/card.md  The card\n")
    for name in ("tax", "shop", "card"):
        (project.root / "wiki" / f"{name}.md").unlink()
    assert project.run("for", "late refund").stdout.endswith("\n" + NAMED + "  wiki/bank.md  The bank\n")
    assert NAMED not in project.run("for", "late refund", "src/pay.ts").stdout  # next to the pages about that file it hardly fits


def test_a_line_counts_more_on_a_page_about_the_same_thing(project):
    project.page("account", body="## Facts\n- Ask the bank before noon.\n- The office is closed on Mondays.\n")
    project.page("money", body="## Facts\n- Ask the bank before noon.\n- A refund takes five days.\n")
    project.run("checked", "account", "money")
    assert heads(project.run("for", "ask the bank about a refund")) == ["wiki/money.md", "wiki/account.md"]


def test_one_line_is_shown_however_long_it_is(project):
    import wiki

    project.page("payment", body="## Facts\n- Refund " + "word " * wiki.SHOWN_WORDS + "\n- Refund later.\n")
    project.run("checked", "payment")
    assert project.run("for", "refund").stdout.count("Refund") == 1


def test_a_rule_comes_first_and_a_fact_last_when_they_fit_as_well(project):
    for heading in ("Decisions", "Facts", "Rules"):
        project.page(heading.lower(), body=f"## {heading}\n- A refund takes five days.\n")
    project.run("checked", "decisions", "facts", "rules")
    assert heads(project.run("for", "refund")) == ["wiki/rules.md", "wiki/decisions.md", "wiki/facts.md"]


ITEMS = """\
## Pitfalls
- The sandbox answers late:
  ```sh
  # wait for it

  sleep 5
  ```
  Then ask again.

  A second paragraph of the item.
- Not this one.

A paragraph
of two lines about nothing.
"""


def test_an_item_is_printed_with_all_that_belongs_to_it(project):
    project.page("payment", body=ITEMS)
    project.run("checked", "payment")
    assert project.run("for", "why is the sandbox late?").stdout == (
        "wiki/payment.md\n  Pitfalls\n  - The sandbox answers late:\n    ```sh\n    # wait for it\n\n    sleep 5\n    ```\n"
        "    Then ask again.\n    A second paragraph of the item.\n").replace("\n\n", "\n  \n") + MORE.format(2)


def test_a_secret_is_never_printed(project):
    project.page("payment", body="## Facts\n- The token of the bank is ghp_" + "a" * 36 + ".\n")
    assert project.run("for", "the token of the bank").stdout.endswith("  Facts\n  - The token of the bank is [github-token].\n")


# The files


@pytest.mark.parametrize("names, end", [("abc", ""), ("abcd", "; 1 more"), ("abcde", "; 2 more")])
def test_it_names_at_most_three_doubts_about_a_page(project, names, end):
    files = [f"src/{name}.ts" for name in names]
    for file in files:
        project.write(file, "1\n")
    project.page("payment", covers=f"[{', '.join(files)}]")
    project.run("checked", "payment")
    for file in files:
        project.write(file, "2\n")
    assert heads(project.run("for", "src/a.ts")) == [f"wiki/payment.md  recheck: src/a.ts changed; src/b.ts changed; src/c.ts changed{end}"]


def test_it_names_what_may_be_wrong_with_a_page(project):
    project.write("src/refund.ts", "x\n")
    project.page("payment")
    project.page("refund", covers="[src/refund.ts, src/pay.ts]", summary="Refunds")
    project.page("hosting", covers=None, summary="Where it runs", body="## Facts\n- In Bangkok.\n")
    project.run("checked", "payment")
    result = project.run("for", "src/pay.ts")
    assert (heads(result), result.returncode) == (["wiki/payment.md", "wiki/refund.md  recheck: never checked"], 0)
    project.run("checked", "refund")
    project.write("src/pay.ts", "export const fee = 2\n")
    (project.root / "src/refund.ts").unlink()
    assert heads(project.run("for", "src/refund.ts"))[0] == "wiki/refund.md  recheck: src/refund.ts is not there; src/pay.ts changed"


@pytest.mark.parametrize("covers, path", [
    ("[src/pay.ts]", "src"), ("[src/pay.ts]", "src/"), ("[src/pay.ts]", "."), ("[src]", "src/new.ts"), ("[src]", "src/deep/new.ts"),
])
def test_it_takes_folders_and_files_that_are_not_there_yet(project, covers, path):
    project.page("payment", covers=covers)
    project.run("checked", "payment")
    result = project.run("for", path)
    assert (result.stdout, result.returncode) == (PAY, 0)


def test_it_finds_the_page_of_a_folder_that_was_deleted(project):
    old = project.write("src/old/pay.ts", "x\n")
    project.page("payment", covers="[src/old/pay.ts]")
    project.run("checked", "payment")
    old.unlink()
    old.parent.rmdir()
    assert heads(project.run("for", "src/old")) == ["wiki/payment.md  recheck: src/old/pay.ts is not there"]


@pytest.mark.parametrize("path, named", [
    ("src/payout.ts", True), ("src/util.ts", True), ("src/pay.ts,", True), ("src/pay.ts:12", True),
    ("src/deep/new.ts", False), ("srcs/new.ts", False), ("README.md", False),
])
def test_a_page_about_other_files_of_the_same_folder_is_near(project, path, named):
    for name in ("src/util.ts", "README.md", "package.json", "src/sub/a.ts"):
        project.write(name, "x\n")
    project.page("payment")
    project.page("deeper", covers="[src/sub/a.ts]")
    project.page("build", covers="[package.json]")  # the project's own folder is no part of it
    project.run("checked", "payment", "deeper", "build")
    result = project.run("for", path)
    assert (result.stdout, result.returncode) == (PAY if named else NOTHING, 0)


@pytest.mark.parametrize("about, path, named", [
    ("[docs/guide.md]", "docs/guide.md", True), ("[docs/guide.md]", "docs", True), ("[docs/guide.md]", "docs/other.md", False),
    ("[docs/guide.md]", "docs/gui", False),
    ("[docs]", "docs/new/page.md", True), ("\n  - docs\n  - 'src/*/lessons'", "src/shop/lessons/a.ts", True),
    ("[src/*/lessons]", "src/shop/lessons", True), ("[src/*/lessons]", "src/shop/lessons/deep/new.ts", True),
    ("[src/*/lessons]", "src/shop", True), ("[src/*/lessons]", "src", True), ("[src/*/lessons]", ".", True),
    ("[src/*/lessons]", "src/shop/pay.ts", False), ("[src/*/lessons]", "src/new.ts", False), ("[src/*/lessons]", "src/shop/old/lessons/a.ts", False),
    ("['**/*.test.ts']", "new.test.ts", True), ("['**/*.test.ts']", "src/shop/deep/new.test.ts", True),
    ("['**/*.test.ts']", "src/shop", True), ("['**/*.test.ts']", "src/pay.ts", False), ("['**/*/pay.ts']", "src/shop/lessons/a.ts", False),
    ("['src/**/lessons/*.ts']", "src/lessons/a.ts", True), ("['src/**/lessons/*.ts']", "src/shop/old/lessons/a.ts", True),
    ("['src/**/lessons/*.ts']", "src/shop/lessons/a.md", False), ("['src/**']", "src/new.ts", True), ("['src/**']", "docs/guide.md", False),
    ("[src/app/[id]]", "src/app/[id]/page.tsx", True), ("[src/app/[id]]", "src/app/i/page.tsx", False),
    ("[src/app/[id]/*.tsx]", "src/app/[id]/page.tsx", True), ("[src/app/[id]/*.tsx]", "src/app/i/page.tsx", False),
])
def test_a_page_is_near_what_it_is_about(project, about, path, named):
    for name in ("docs/guide.md", "docs/other.md", "src/lessons/a.ts", "src/shop/pay.ts", "src/shop/lessons/a.ts", "src/shop/lessons/a.md",
                 "src/shop/old/lessons/a.ts", "src/shop/deep/a.test.ts", "src/app/[id]/page.tsx", "src/app/i/page.tsx", "lib/fee.ts"):
        project.write(name, "x\n")
    project.page("payment", covers="[lib/fee.ts]", about=about)
    assert project.run("checked", "payment").returncode == 0
    result = project.run("for", path)
    assert (result.stdout, result.returncode) == (PAY if named else NOTHING, 0)


def test_the_nearest_page_comes_first_and_each_page_once(project):
    project.write("src/stock.ts", "x\n")
    project.write("lib/fee.ts", "x\n")
    project.page("wide", covers="[lib/fee.ts]", about="['**/*.ts']", summary="How we write it")
    project.page("beside", covers="[src/pay.ts, lib/fee.ts]")
    project.page("stock", covers="[src/stock.ts]", summary="Stock")
    project.run("checked", "wide", "beside", "stock")
    assert heads(project.run("for", "src/stock.ts", "src/stock.ts", "src/new.ts")) == ["wiki/stock.md", "wiki/beside.md", "wiki/wide.md"]


@pytest.mark.parametrize("path", ["pay.ts", "src/pay.ts", "../src/pay.ts"])
def test_it_works_from_a_subfolder(project, path):
    project.page("payment")
    project.run("checked", "payment")
    assert project.run("for", path, cwd="src").stdout == PAY


@pytest.mark.parametrize("path, cwd", [("Dockerfile", "."), ("src/Dockerfile", "."), ("Dockerfile", "src"), ("src", "."), ("a b.ts", "src")])
def test_what_is_there_is_a_path_and_not_a_word(project, path, cwd):
    """Also without a dot or a slash in its name, and with a space."""
    for file in ("Dockerfile", "src/Dockerfile", "src/a b.ts"):
        project.write(file, "x\n")
    project.page("payment", covers="[Dockerfile, src]", body="## Rules\n- Never floats.\n")
    project.run("checked", "payment")
    assert project.run("for", path, cwd=cwd).stdout == PAY


@pytest.mark.parametrize("path, cwd", [
    ("cards/new.ts", "src"), ("src/cards/new.ts", "src"), ("../src/cards/new.ts", "src"), ("src/cards/deep/er/new.ts", "src"), ("new.ts", "src/cards"),
])
def test_it_finds_a_file_that_is_not_there_yet_from_a_subfolder(project, path, cwd):
    project.write("src/cards/visa.ts", "x\n")
    project.page("payment", covers="[src/cards]")
    project.run("checked", "payment")
    assert project.run("for", path, cwd=cwd).stdout == PAY


def test_it_takes_an_absolute_path_also_through_a_link_to_the_project(project, tmp_path):
    os.symlink(project.root, tmp_path / "link")
    project.page("payment")
    project.run("checked", "payment")
    for folder in (project.root, tmp_path / "link"):
        assert project.run("for", str(folder / "src" / "pay.ts")).stdout == PAY
        assert project.run("for", "src/pay.ts", script=str(folder / "wiki" / "wiki.py")).stdout == PAY


def test_it_refuses_a_path_outside_the_project(project):
    project.page("payment")
    result = project.run("for", "src/pay.ts", "../other/x.ts")
    assert (result.stdout, result.returncode) == ("", 2)
    assert "../other/x.ts is outside the project" in result.stderr
