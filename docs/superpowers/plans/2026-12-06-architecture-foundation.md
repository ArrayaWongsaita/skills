# Architecture Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the versioned architecture contract file, the record of its versions, the per-skill record of what each skill relies on, a test that fails until every dependent skill is reviewed, and `impact.py`, so editing something others rely on flags them.

**Architecture:** One seed `contract.md` carries a `Contract version:` line and `##` sections. A recorder stores each contract version's content hash in `contract-versions.json` (the `part-slides` `record_template_versions.py` pattern). Any skill that relies on the contract or on another skill's heading or file carries a `reviewed-against.json`; one pytest module checks every such record against the live repo. `impact.py` lists the dependents of a section or a skill.

**Tech Stack:** Python 3.11+ standard library, pytest (run with `uv run --no-project --python 3.12 --with pytest`).

**Spec:** `docs/superpowers/specs/2026-12-06-architecture-skill-family-design.md` (sections "The contract and the dependency record", "Calls made after the builder check" items 1, 3 and 6). This plan is build item 1 only; no skill is created.

## Global Constraints

- Scripts are stdlib Python 3.11 or later; each script puts its own folder on `sys.path`.
- Tests are pytest, never call GitHub or a model provider, and `conftest.py` puts `scripts/` on `sys.path`.
- All code, comments, docs and commit messages are in English. Commits are Conventional Commits with the skill as scope; here the scope is `architecture`. One commit per change.
- The repo is public: no developer home path and no content from the owner's projects in any file or fixture; fixtures are made-up.
- The contract file lives at `skills/architecture/arch-core/template/contract.md`. `arch-core` has no `SKILL.md` yet (build item 3), so the folder must not be mistaken for a skill by `skills/*/*/SKILL.md` globs.
- Contract versions are `MAJOR.MINOR.PATCH`: a breaking change of layout, suffix list or dependency rule is MAJOR; an addition is MINOR.
- A dependent skill's record is `skills/<category>/<skill>/reviewed-against.json`.
- The default (and the first) contract version is `0.1.0`; its decisions are labelled provisional.

## Review Focus

1. A contract text edited while its `Contract version:` line stays the same: the version check must fail and say to bump the version and run the recorder.
2. A `## ` line inside a fenced code block is not a section; a duplicate section name is an error.
3. Windows line endings in `contract.md` must not change its hash.
4. A skill name that exists in two categories is ambiguous: the check fails and names both folders.
5. A malformed `reviewed-against.json` fails with a message naming the file, not a traceback; a recorded version lower than the latest recorded one is refused.

## File Structure

- Create `skills/architecture/arch-core/template/contract.md`: the seed contract.
- Create `skills/architecture/contract-versions.json`: recorded versions (written by the recorder).
- Create `skills/architecture/scripts/contract_lib.py`: parsing, hashing, recording, checking. One responsibility: everything about the contract and the dependency records, no printing.
- Create `skills/architecture/scripts/record_contract_versions.py`: command line for recording.
- Create `skills/architecture/scripts/impact.py`: command line for dependents.
- Create `skills/architecture/tests/conftest.py`, `test_contract_versions.py`, `test_dependency_records.py`, `test_impact.py`.
- Modify `AGENTS.md`: the test command and the rule for changing the contract.

---

### Task 1: Contract parsing, hashing, recording

**Files:**
- Create: `skills/architecture/scripts/contract_lib.py`
- Create: `skills/architecture/scripts/record_contract_versions.py`
- Create: `skills/architecture/arch-core/template/contract.md`
- Create: `skills/architecture/contract-versions.json` (by running the recorder)
- Create: `skills/architecture/tests/conftest.py`
- Test: `skills/architecture/tests/test_contract_versions.py`

**Interfaces:**
- Produces, in `contract_lib.py`:
  - `class ContractError(Exception)`
  - `ARCH_DIR: Path` (the `skills/architecture` folder), `CONTRACT_PATH: Path`, `VERSIONS_PATH: Path`
  - `text_hash(text: str) -> str`: SHA-256 hex of the text after `\r\n` and `\r` become `\n`
  - `contract_version(text: str) -> str`: the one line matching `^Contract version: (\d+\.\d+\.\d+)$`; zero or several raise `ContractError`
  - `contract_sections(text: str) -> list[str]`: level-2 headings (`## Name`, stripped) outside fenced code blocks; a duplicate raises `ContractError`
  - `load_versions(path: Path) -> list[dict]`: entries `{"version", "hash", "note"}` in recorded order; a missing file is `[]`; malformed JSON raises `ContractError` naming the file
  - `record(contract_path: Path, versions_path: Path, note: str = "") -> str | None`: records the current version and hash and returns the version; returns `None` when that exact version and hash is already recorded; raises `ContractError` when the version is recorded with a different hash, or is lower than the latest recorded version
  - `check_versions(contract_path: Path, versions_path: Path) -> list[str]`: problem messages, empty when the current version is recorded with the current hash
- Produces in `conftest.py`: fixtures `scripts_dir`, and `tmp_contract(tmp_path)` returning a made-up contract file path with version `1.0.0` and sections `Layout` and `Rules`.

- [ ] **Step 1: Write `conftest.py` and the failing tests**

`conftest.py` puts `skills/architecture/scripts` on `sys.path` (same style as `skills/teaching/part-slides/tests/conftest.py`) and defines the fixtures above.

In `test_contract_versions.py`, one test each, with these assertions:
- `test_version_is_read_from_the_version_line`: `contract_version("Contract version: 1.2.3\n")` is `"1.2.3"`.
- `test_missing_or_repeated_version_line_is_an_error`: no line and two lines each raise `ContractError`; `Contract version: 1.2` (not three numbers) raises.
- `test_sections_are_level_two_headings`: `"## A\ntext\n### B\n## C\n"` gives `["A", "C"]`.
- `test_heading_inside_a_code_fence_is_not_a_section` (Review Focus 2): text with a fenced block containing `## Fake` gives only the real sections.
- `test_duplicate_section_is_an_error`.
- `test_crlf_does_not_change_the_hash` (Review Focus 3): `text_hash("a\nb\n") == text_hash("a\r\nb\r\n")`, and a changed word changes it.
- `test_record_writes_version_hash_and_note`: after `record(tmp_contract, versions, "first")`, `load_versions` returns one entry with version `1.0.0`, `hash == text_hash(<file text>)`, note `"first"`.
- `test_recording_twice_is_a_no_op`: second `record` returns `None` and the file still has one entry.
- `test_edited_text_with_same_version_is_refused_and_check_names_the_fix` (Review Focus 1): after recording, append a line to the contract; `record` raises `ContractError`; `check_versions` returns one message containing `"bump"` and `"record_contract_versions.py"`.
- `test_new_version_is_recorded_after_the_old_one`: change the version line to `1.1.0` and edit the text; `record` returns `"1.1.0"` and the file has two entries in that order; `check_versions` returns `[]`.
- `test_lower_version_than_the_latest_is_refused` (Review Focus 5).
- `test_unrecorded_contract_is_reported`: `check_versions` against a missing versions file returns one message naming the version.
- `test_malformed_versions_json_names_the_file` (Review Focus 5): writing `{` into the versions file makes `load_versions` raise `ContractError` whose message contains the file name.
- `test_the_shipped_contract_is_recorded`: `check_versions(CONTRACT_PATH, VERSIONS_PATH) == []` (fails until Step 6).

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests/test_contract_versions.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'contract_lib'`.

- [ ] **Step 3: Implement `contract_lib.py` with the signatures above**

Use `hashlib.sha256`, `re` and `json`. Decide the section parser with a simple fence toggle on lines starting with three backticks. The `check_versions` messages: no record for the current version → `contract version <v> is not recorded: run python3 skills/architecture/scripts/record_contract_versions.py`; same version, different hash → `contract text changed but version <v> did not: bump the version line, then run python3 skills/architecture/scripts/record_contract_versions.py`. Write `contract-versions.json` as `{"versions": [...]}` with indent 1 and a trailing newline.

- [ ] **Step 4: Implement `record_contract_versions.py`**

Command line: `record_contract_versions.py [--note TEXT]`; puts its own folder on `sys.path`, calls `contract_lib.record(CONTRACT_PATH, VERSIONS_PATH, note)`, prints the version when one is recorded or `already recorded` otherwise, prints a `ContractError` to stderr and exits 1.

- [ ] **Step 5: Create the seed contract**

Create `skills/architecture/arch-core/template/contract.md` with exactly this content:

````markdown
# Architecture contract

Contract version: 0.1.0

The rules every architecture skill relies on. A change here changes what the skills teach: bump the version (MAJOR for a breaking change of layout, suffix list or dependency rule; MINOR for an addition), run `python3 skills/architecture/scripts/record_contract_versions.py`, then review every skill that `python3 skills/architecture/scripts/impact.py contract` lists.

## Layout

Per module: `src/modules/<name>/{domain,application,infrastructure,presentation,composition}` plus `<name>.public-api.ts`. Shared kernel in `src/shared/`. Stack entry points in `src/hosts/`.

## File suffixes

Each role has its own folder and one suffix: `.entity .vo .rule .rejection .event .repository .use-case .command .query .port .mapper .adapter .fake .request .response .router .controller .nest-module .cli .composition .public-api .predicate .type .host`. `.spec` and `.contract` are allowed as extra tails.

## Dependency rules

Domain is pure. Application is framework-free. Core uses no Node built-ins. Infrastructure and presentation do not import each other. Only `infrastructure/adapters/*.adapter.ts` call other modules, and only through their `*.public-api.ts`. Value objects do not import entities. Rules stay pure. Shared knows no module.

## Results and predicates

Results are data: `Result`, `accept`, `reject`, `isAccepted`, `isRejected`. In the core, named predicates (`isMissing`, `isPresent`) replace `!`, `=== null` and ternaries.

## Provisional decisions

Provisional in 0.1.0; changing one is a MAJOR bump: immutable entities; results as data (a team convention, not a verdict in the Result-versus-exception debate); the shared kernel limited to money and product id; a lint rule against `as` casts on branded types; full readability strictness only in domain and application.

## Limits

Not solved by this contract: a crash between charging and saving, concurrent stock reservation, a unit of work across aggregates. Skills state these as limits.
````

- [ ] **Step 6: Record it and run the tests**

Run: `python3 skills/architecture/scripts/record_contract_versions.py --note "seed contract"` — expected output `0.1.0`.
Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests/test_contract_versions.py -q` — expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add skills/architecture
git commit -m "feat(architecture): add the versioned contract and its version record"
```

---

### Task 2: The dependency record and its test

**Files:**
- Modify: `skills/architecture/scripts/contract_lib.py`
- Test: `skills/architecture/tests/test_dependency_records.py`

**Interfaces:**
- Consumes: `ContractError`, `contract_version`, `contract_sections`, `CONTRACT_PATH` from Task 1.
- Produces, in `contract_lib.py`:
  - `SKILLS_ROOT: Path` (the repo's `skills` folder)
  - `find_skill_dirs(skills_root: Path, name: str) -> list[Path]`: every folder `skills/*/<name>` (it need not hold a `SKILL.md` yet, because `arch-core` is a folder before it is a skill)
  - `load_record(path: Path) -> dict`: validated record `{"contract": str | None, "sections": list[str], "skills": list[dict]}`; each `skills` entry has `"skill"` and either `"heading"` or `"file"` (both allowed: a heading inside that file; default file `SKILL.md`); malformed JSON, a wrong type or an unknown key raises `ContractError` naming the file
  - `find_records(skills_root: Path) -> list[Path]`: every `skills/*/*/reviewed-against.json`
  - `check_record(path: Path, skills_root: Path, contract_text: str) -> list[str]`: problem messages; empty when valid. Checks: `contract` equals the current contract version; each listed section exists; each linked skill resolves to exactly one folder; the linked file exists; the linked heading is present as a Markdown heading line in that file
  - `check_all(skills_root: Path, contract_path: Path) -> list[str]`: all problems of all records, each prefixed with the record's path relative to `skills_root`

- [ ] **Step 1: Write the failing tests**

In `test_dependency_records.py`, build a made-up `skills` tree under `tmp_path` with a helper (`make_skill(root, category, name, skill_md="")`, `make_record(root, category, name, data)`), and a contract text with version `1.0.0` and sections `Layout`, `Rules`. Tests:
- `test_a_matching_record_has_no_problems`: skill `a` in `meta` with record `{"contract": "1.0.0", "sections": ["Layout"], "skills": []}`.
- `test_old_contract_version_is_reported`: record says `"0.9.0"`; the problem mentions `0.9.0` and `1.0.0` and says to review the skill and update `reviewed-against.json`.
- `test_missing_section_is_reported`: a section `Gone`.
- `test_link_to_a_heading_that_exists_passes_and_one_that_vanished_fails`: skill `b` relies on `{"skill": "c", "heading": "Work split"}`; `c/SKILL.md` has `## Work split` → no problems; remove the heading → one problem naming `c` and `Work split`.
- `test_link_to_a_file_heading`: `{"skill": "c", "file": "references/x.md", "heading": "Steps"}` checks that file; a missing file is reported.
- `test_link_to_an_unknown_skill_is_reported`.
- `test_same_skill_name_in_two_categories_is_ambiguous` (Review Focus 4): `c` in `meta` and in `teaching`; one problem naming both folders.
- `test_malformed_record_names_the_file` (Review Focus 5): `{` in the record file → the message contains the record's relative path and no `Traceback`; also an unknown key `"extra"` and `"sections": "Layout"` (a string) are reported.
- `test_a_record_without_contract_key_may_still_link_skills`: `contract` is optional; only links are checked.
- `test_check_all_collects_every_record_and_prefixes_the_path`.
- `test_the_real_repo_records_are_current`: `check_all(SKILLS_ROOT, CONTRACT_PATH) == []` with the message `"review the skill, then update its reviewed-against.json"` in the assertion text (this is the test that fails when the real contract changes).

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests/test_dependency_records.py -q`
Expected: FAIL with `ImportError` or `AttributeError` for the new names.

- [ ] **Step 3: Implement the functions above in `contract_lib.py`**

Heading match: a line that starts with one to six `#`, a space, then the heading text equal to the linked text after stripping. Reuse the fence toggle from `contract_sections` so a `#` inside a fence is not a heading. Messages are one line each and begin with what is wrong, then the fix.

- [ ] **Step 4: Run the tests**

Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q`
Expected: all pass (the real-repo test passes vacuously: no record exists yet).

- [ ] **Step 5: Commit**

```bash
git add skills/architecture
git commit -m "feat(architecture): check the records of what each skill relies on"
```

---

### Task 3: `impact.py`

**Files:**
- Modify: `skills/architecture/scripts/contract_lib.py`
- Create: `skills/architecture/scripts/impact.py`
- Test: `skills/architecture/tests/test_impact.py`

**Interfaces:**
- Consumes: `find_records`, `load_record`, `contract_sections`, `find_skill_dirs`, `ContractError`.
- Produces, in `contract_lib.py`: `dependents(skills_root: Path, contract_text: str, target: str) -> list[tuple[str, str]]`. `target` is `contract` (every skill with a `contract` key), a contract section name (skills listing that section), or a skill name (skills linking it). Each result is `(path relative to skills_root, what it relies on)`, sorted. A `target` that is none of the three raises `ContractError` naming it.
- Produces: `impact.py <target>` prints one `path · relies on` line per dependent; nothing when no one depends; exit 0. An unknown target prints the error to stderr and exits 2.

- [ ] **Step 1: Write the failing tests**

Using the tmp tree helpers (put them in `conftest.py` as fixtures if both test files need them; move them there, do not duplicate):
- `test_contract_target_lists_every_skill_with_a_contract_key`.
- `test_section_target_lists_only_skills_that_rely_on_it`.
- `test_skill_target_lists_skills_that_link_it_with_the_heading`: the line for `b` reads `b-path · arch heading "Work split"` style; assert it contains the heading text.
- `test_no_dependents_gives_an_empty_list`.
- `test_unknown_target_is_an_error`.
- `test_command_line_exit_codes`: run `impact.py` through `subprocess` against the real repo with target `contract` (exit 0, empty output now) and with `nonsense` (exit 2, stderr names it).

- [ ] **Step 2: Run to verify they fail**

Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests/test_impact.py -q`
Expected: FAIL (`dependents` and `impact.py` do not exist).

- [ ] **Step 3: Implement `dependents` and `impact.py`**

`impact.py` puts its own folder on `sys.path`, reads `CONTRACT_PATH`, calls `dependents(SKILLS_ROOT, text, sys.argv[1])`. With no argument it prints usage to stderr and exits 2.

- [ ] **Step 4: Run all architecture tests**

Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add skills/architecture
git commit -m "feat(architecture): add impact.py to list what relies on a section or a skill"
```

---

### Task 4: The rule in `AGENTS.md`, and a whole-repo check

**Files:**
- Modify: `AGENTS.md` (Layout list, the Tests block, and a new section after "A new skill")
- Test: `skills/architecture/tests/test_agents_rule.py`

**Interfaces:**
- Consumes: the scripts' file names and the test command from Tasks 1 to 3.

- [ ] **Step 1: Write the failing test**

`test_agents_md_names_the_contract_workflow`: reads the repo's `AGENTS.md` and asserts it contains `skills/architecture/scripts/record_contract_versions.py`, `skills/architecture/scripts/impact.py`, `reviewed-against.json`, and the test command `pytest skills/architecture/tests -q`. Also asserts every path it names exists in the repo.

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests/test_agents_rule.py -q`
Expected: FAIL (strings missing from `AGENTS.md`).

- [ ] **Step 3: Edit `AGENTS.md`**

- In "Layout": one bullet for `skills/architecture/` (the contract, its version record, `reviewed-against.json` records, `scripts/`, `tests/`).
- In the Tests block, add `# architecture` and `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q`.
- New section "Changing the architecture contract or a skill others rely on", with the steps: edit `skills/architecture/arch-core/template/contract.md`; bump `Contract version:` (MAJOR for a breaking change of layout, suffix list or dependency rule, MINOR for an addition); run `python3 skills/architecture/scripts/record_contract_versions.py --note "<why>"`; run `python3 skills/architecture/scripts/impact.py contract` and review every skill it lists, then update the `contract` value in that skill's `reviewed-against.json`; for a heading or file another skill links, run `impact.py <skill-name>` before renaming it. State that the test only proves a review was recorded, not that it was right. Keep it under 15 lines.

- [ ] **Step 4: Run every architecture test, and the repo-hook tests**

Run: `uv run --no-project --python 3.12 --with pytest pytest skills/architecture/tests -q` — expected: all pass.
Run: `uv run --no-project --python 3.12 --with pytest pytest skills/meta/report-skill-issue/tests -q` — expected: all pass (the home-path and frontmatter checks cover the new files).

- [ ] **Step 5: Commit**

```bash
git add AGENTS.md skills/architecture/tests/test_agents_rule.py
git commit -m "docs(architecture): add the contract change workflow to AGENTS.md"
```

---

## Self-review

- **Spec coverage:** the contract with a version and sections (Task 1); `contract-versions.json` with a recorder modelled on `record_template_versions.py` (Task 1); `reviewed-against.json` with contract version, sections and skill/heading/file links, and a test that fails on a stale version, a missing section or a vanished link (Task 2); `impact.py` for sections and skills (Task 3); the `AGENTS.md` rule (Task 4). The spec's "which contract sections each skill relies on" is left to the later skills, as it says.
- **Not covered, on purpose:** the scaffold script that copies the contract into a user's project (belongs to `arch-core`, item 3); creating any `reviewed-against.json` (each later skill adds its own).
- **Known limit, matches the spec:** a passing test proves a review was recorded, and that a linked heading still exists; it does not prove the heading's meaning is unchanged.
- **Type consistency:** `ContractError`, `contract_version`, `contract_sections`, `load_versions`, `record`, `check_versions`, `find_skill_dirs`, `load_record`, `find_records`, `check_record`, `check_all` and `dependents` keep one signature across tasks.
