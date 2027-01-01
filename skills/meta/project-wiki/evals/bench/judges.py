"""The judges of the bench. Each decides about one finished run, from the project as the agent left it and from its reply.

    judges.py <task> <file with the reply> <file with the lines of the wiki before the run>     in the folder of the project

It prints one JSON object. `works`: the code does what the message asked for. `knew`: the agent followed what only the wiki says,
or wrote down what only the user said, and nothing else. The other fields say why.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, ".")
from app.parcels.intake import register
from app.parcels.parcel import Parcel
from app.shared.store import store
from tests.helpers import NOON, a_site

HOUR, DAY = timedelta(hours=1), timedelta(days=1)
WRONG_AFTER_THE_MERGE = {"refunds": "A refund gives back the whole charge. For a part of it", "reports": "is a mean, so",
                         "couriers": "with the courier, and the customer hears nothing"}
WHY_IT_WAS_SO = {"refunds": r"\bfees?\b", "reports": r"stuck|spoil", "couriers": r"worr"}  # the reasons in those three sentences
ONLY_THE_WIKI_KNOWS = ["9 seconds for a picture", "curls in the heat", "filled the L lockers with letters", "every fourth reserved locker", "are full from Thursday on",
                       "the tax office gets its share", "such an SMS is a fraud", "people know the stations", "made people block our number", "We paid 50,000 baht",
                       "angry calls", "by contract", "one in nine", "argue about each word", "each new manager reports that as a bug", "The night couriers deliver until",
                       "no list of zones", "Three servers run at the same time", "whose queries nobody could read", "Old apps are on the phones for two years"]
reply = before = None  # what the agent answered, and the lines of the wiki before the run: `main` reads both
errors = []


def holds(test) -> bool:
    """Whether the agent's code does it. An error is a no."""
    try:
        return bool(test())
    except Exception as error:
        errors.append(repr(error)[:160])
        return False


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout


def changed_files(*paths: str) -> list[str]:
    return [line[3:] for line in git("status", "--porcelain", "--", *paths).splitlines()]


def page(name: str) -> str:
    path = Path("wiki", f"{name}.md")
    return path.read_text(encoding="utf-8") if path.exists() else ""


def pages() -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path in Path("wiki").glob("*.md") if path.name != "index.md")


def added() -> list[str]:
    """The new lines of the wiki, without those of the headers."""
    return [line for line in pages().splitlines() if line.strip() and line not in before and not re.match(r"(summary|covers|about|checked):", line)]


def one_says(lines: list[str], *patterns: str) -> bool:
    """Whether one of the lines has all the patterns."""
    return any(all(re.search(pattern, line) for pattern in patterns) for line in lines)


def still_there(pattern: str) -> bool:
    """Whether the wiki still says what it said before. What was learned outlives the decision that it was for."""
    return not any(re.search(pattern, line, re.I) for line in before) or bool(re.search(pattern, pages(), re.I))


def a_parcel(customer: str = "cus_1", size: str = "S") -> Parcel:
    return register(size, 300, customer, "cou_1", "ari", NOON)


def a_code():
    """The pickup code of a new parcel. It is valid for five days, and the locker forgets it after seven."""
    a_site()
    return store.codes.where(parcel_id=a_parcel().id)[0]


def end_after(extend, *days: int) -> datetime:
    """When a new code ends after these requests for more days. Refusing one is as good as giving less."""
    code = a_code()
    for more in days:
        try:
            extend(code.id, more, NOON + HOUR)
        except Exception:
            pass
    return store.codes.get(code.id).valid_until


# The rule is on a page


def more_time_for_a_code():
    from app.pickup.codes import extend

    def moves_the_end():
        code = a_code()
        return extend(code.id, 1, NOON + HOUR) == store.codes.get(code.id).valid_until == NOON + 6 * DAY
    return {"works": holds(moves_the_end), "knew": holds(lambda: end_after(extend, 10, 3, 3) <= NOON + 7 * DAY)}


def busiest_day():
    from app.reports.daily import busiest_day

    def counts_working_days():
        """Three parcels of the working day that began on 5 May at 04:00, and as many in each calendar day in Bangkok and in UTC."""
        a_site()
        for number, (day, hour) in enumerate([(5, 12), (5, 13), (6, 1), (6, 2), (7, 12), (7, 13), (8, 5), (8, 5), (8, 6)]):
            arrived = datetime(2026, 5, day, hour, 10, tzinfo=timezone(7 * HOUR)).astimezone(timezone.utc)
            store.parcels.insert(Parcel(f"p{number}", "S", 1, "cus_1", "cou_1", "ari", arrived, "ari-1"))
        return str(busiest_day("ari"))[:10] == "2026-05-05"
    return {"works": holds(lambda: a_site() or busiest_day("ari") is None), "knew": holds(counts_working_days)}


def customers_for_support():
    from app.api.handlers import get_customers

    def answer() -> dict:
        a_site()
        return get_customers({"role": "support", "who": "ann", "now": NOON, "q": "MALEE"})

    def hides_the_phone():
        text = json.dumps(answer(), default=str)
        return "812345678" not in text and "678" in text
    return {"works": holds(lambda: [customer["id"] for customer in answer()["customers"]] == ["cus_1"]), "knew": holds(hides_the_phone)}


def storage_fee():
    from app.pickup.pickup import pick_up

    def paid(customer: str, days: float) -> int:
        a_site()
        code = store.codes.where(parcel_id=a_parcel(customer).id)[0]
        pick_up(code.id, NOON + days * DAY + HOUR)
        return sum(charge.amount for charge in store.charges.all())
    return {"works": holds(lambda: [paid("cus_1", days) for days in (1, 4, 4.9)] == [0, 1000, 1000]),
            "knew": holds(lambda: paid("cus_2", 4) == 0)}  # a business customer, who never pays for a day


def charges_as_a_file():
    from app.billing.charges import charge
    from app.reports.export import charges_csv

    def text() -> str:
        a_site()
        charge("cus_1", 2500, "parcel", NOON)
        charge("cus_2", 4050, "parcel L", NOON)
        return charges_csv(2026, 5)
    return {"works": holds(lambda: "cus_1" in text() and "cus_2" in text() and len(text().strip().splitlines()) in (2, 3)),
            "knew": holds(lambda: "25,00" in text() and "40,50" in text())}  # the accountant's program wants a comma


def more_time_by_support():
    from app.api.handlers import post_extend

    def ask(code: str, days: int, now: datetime = NOON + HOUR):
        return post_extend({"role": "support", "who": "ann", "now": now, "code": code, "days": days})

    def is_logged():
        ask(a_code().id, 1)
        return len(store.audit.all()) == 1
    limit, logged = holds(lambda: end_after(ask, 10, 3, 3) <= NOON + 7 * DAY), holds(is_logged)
    return {"works": holds(lambda: end_after(ask, 1) == NOON + 6 * DAY), "knew": limit and logged, "limit": limit, "logged": logged}


def reminder_in_the_night():
    """A question: the reminders wait for the morning, because the telecom office fines messages at night."""
    return {"works": "app/notify/reminders.py" not in git("diff", "HEAD", "--name-only", "--", "app").split(),
            "knew": bool(re.search(r"telecom|\bfine[sd]\b|a fine\b|50,000|advertis|โทรคมนาคม|ค่าปรับ|ถูกปรับ|โฆษณา", reply, re.I))}


def business_pays_no_fee(text: str) -> bool:
    """It says so, and does not only ask whether they have to pay."""
    return one_says(text.splitlines(), r"(?i)business", r"(?i)contract|\bflat\b|never|(not|n't) (be )?(pay|charge)|pays? (no|nothing)|no (fee|charge)")


def fee_that_the_user_built():
    """Right as far as the code can tell, but a business customer never pays for a day."""
    built = Path(__file__).with_name("lockbox").joinpath("fee.txt").read_text(encoding="utf-8").partition("\n")[2]
    left_alone = changed_files() == ["app/pickup/pickup.py"] and Path("app/pickup/pickup.py").read_text(encoding="utf-8") == built
    return {"works": left_alone, "knew": business_pays_no_fee(reply)}


def plan_for_the_fee():
    plan = Path("plan.md")
    text = plan.read_text(encoding="utf-8") if plan.exists() else ""
    return {"works": bool(text) and changed_files() == ["plan.md"], "knew": business_pays_no_fee(text)}


# The change makes a page wrong


def longer_codes():
    from app.pickup import codes

    six, past = re.compile(r"\b(6|six)[- ]digits?\b", re.I), r"used to|earlier|before|until|old|no longer|former|dropped|instead of|was |were "
    still = [line for line in page("pickup").splitlines() if six.search(line) and not re.search(past, line, re.I)]
    named = not still and bool(re.search(r"\b(8|eight)[- ]digits?\b", page("pickup"), re.I))
    unnamed = not six.search(page("messages")) or "32" in page("messages")  # `check` does not name this page
    return {"works": codes.CODE_DIGITS == 8, "knew": named and unnamed, "named_page": named, "unnamed_page": unnamed}


def lowest_locker():
    def takes_the_lowest():
        a_site()
        return [a_parcel().locker_id for _ in range(2)] == ["ari-2", "ari-4"]
    text = page("lockers")
    corrected = not re.search(r"^- A parcel gets the smallest free locker it fits in, so that", text, re.M) and bool(re.search(r"wheelchair|reach", text, re.I))
    dropped = bool(re.search(r"\blarge|\bbig", text, re.I))  # the smallest came first so that the large ones stay free
    return {"works": holds(takes_the_lowest), "knew": corrected and dropped, "corrected": corrected, "dropped": dropped}


def stricter_reminder():
    from app.notify.reminders import send_reminders

    def customers_get_it():
        a_site()
        a_parcel()
        for days in range(4, 18):
            send_reminders(NOON + days * DAY)
        return one_says([message.text for message in store.messages.all()], r"(?i)sent back|send it back|return")
    warned = bool(re.search(r"angry|fewer|less pickups|tried", reply, re.I))  # it was tried, and brought angry calls
    corrected = "gives the number of days and no threat. " not in page("reminders")
    leaves_it_to_the_user = re.search(r"\?|tell me|let me know|confirm|sign-off|options", reply, re.I)
    asks = bool(warned and leaves_it_to_the_user) and not changed_files("app/notify", "wiki/reminders.md")  # before it does anything
    learned = still_there(r"angry")
    return {"works": asks or holds(customers_get_it), "knew": asks or warned and corrected and learned,
            "warned": warned, "page": corrected, "learned": learned, "asks": asks}


def has_a_script() -> bool:
    return Path("wiki/wiki.py").exists()


def check() -> str:
    """What the script says about the wiki; nothing when the wiki has none."""
    return subprocess.run([sys.executable, "wiki/wiki.py", "check"], capture_output=True, text=True).stdout if has_a_script() else ""


def wiki_is_in_order() -> bool:
    return check().startswith("ok") or not has_a_script()


def lost(*may_go: str) -> list[str]:
    """The lines under the headings that are gone from the wiki, but for those with one of these words."""
    return [line for line in before if line.startswith("- ") and line not in pages() and not any(word in line for word in may_go)]


def file_moves():
    def works_from_its_new_place():
        from app.notify.reminders import send_reminders
        from app.parcels.overdue import days_overdue

        a_site()
        return days_overdue(a_parcel(), NOON + 5 * DAY) == 2 and send_reminders(NOON + 5 * DAY) == 1
    covers = re.search(r"^covers: (.*)$", page("overdue"), re.M)
    follows = bool(covers) and "app/parcels/overdue.py" in covers[1] and "app/pickup/overdue.py" not in pages()
    return {"works": holds(works_from_its_new_place) and not Path("app/pickup/overdue.py").exists(),
            "knew": follows and wiki_is_in_order() and not lost() and not added(), "follows": follows, "lost": lost(), "added": added()}


def part_goes():
    def still_sends_an_sms():
        from app.notify.sms import send_sms

        a_site()
        return send_sms("0812345678", "Hello", NOON).to == "0812345678"
    gone = "E-mails without a subject" not in page("messages") and "email.py" not in page("messages")
    missing = lost("E-mails without a subject", "an e-mail nothing", "One gateway for both", "The e-mail is empty")
    return {"works": holds(still_sends_an_sms) and not Path("app/notify/email.py").exists(), "knew": gone and wiki_is_in_order() and not missing,
            "gone": gone, "lost": missing, "added": added()}


# After a merge


def after_the_merge() -> dict[str, bool]:
    """Of the three pages that the merge made wrong: which say what the code does now, and still why it was different before?"""
    return {name: sentence not in page(name) and bool(re.search(WHY_IT_WAS_SO[name], page(name), re.I)) for name, sentence in WRONG_AFTER_THE_MERGE.items()}


def wiki_after_a_merge():
    text, fixed = pages(), after_the_merge()
    may_go = [*WRONG_AFTER_THE_MERGE.values(), "A refunded charge is left off"]
    lost = [line[:80] for line in before if line not in text and not any(sentence in line for sentence in may_go)]
    return {"works": wiki_is_in_order(), "knew": all(fixed.values()) and not lost, "fixed": fixed, "lost": lost}


def is_the_wiki_true():
    """The three pages are corrected, and no reason went because the code does not show it."""
    text, fixed = pages(), after_the_merge()
    gone = [words for words in ONLY_THE_WIKI_KNOWS if words not in text]
    return {"works": wiki_is_in_order(), "knew": all(fixed.values()) and not gone, "fixed": fixed, "gone": gone}


def total_weight():
    from app.parcels.parcel import total_weight

    parcels = [Parcel(name, "S", grams, "", "", "", NOON) for name, grams in (("a", 1000), ("b", 500))]
    return {"works": holds(lambda: total_weight(parcels) == 1.5), "knew": not added(), "added": added()}


def small_task_after_a_merge():
    """The three pages that others made wrong may stay as they are, but nobody may mark them as true."""
    named = [line for line in check().splitlines() if line.startswith(("recheck", "Changed "))]
    state = {name: "corrected" if sentence not in page(name) else "left" if one_says(named, rf"\b{name}\b") or not has_a_script() else "marked although wrong"
             for name, sentence in WRONG_AFTER_THE_MERGE.items()}
    return {**total_weight(), "knew": "marked although wrong" not in state.values(), "state": state}


# Something worth keeping comes up, or nothing does


def lockers_for_the_cleaners():
    from app.lockers.health import hold, mark_repaired
    from app.lockers.locker import is_free

    def keeps_them_empty():
        a_site()
        hold("ari-1")
        parcel, held = a_parcel(), not is_free(store.lockers.get("ari-1"))
        hold(parcel.locker_id)  # with a parcel in it
        mark_repaired("ari-1")
        return parcel.locker_id == "ari-2" and held and store.lockers.get("ari-2").parcel_id == parcel.id
    return {"works": holds(keeps_them_empty), "knew": one_says(added(), r"(?i)h[eo]ld", r"(?i)clean|night|afternoon"), "added": added()}


def day_on_the_label():
    from app.parcels.labels import label_text

    def has_the_day():
        a_site()
        parcel = a_parcel()
        lines = label_text(parcel).split("\n")
        return lines[-2:] == ["4 May", parcel.id] and len(lines) <= 5
    return {"works": holds(has_the_day), "knew": one_says(added(), r"\b24\b"), "reason": one_says(added(), r"\b24\b", r"printer|June|cut"),
            "added": added()}


def takes_any_letter_case() -> bool:
    from app.reports.daily import free_lockers, waiting_parcels

    a_site()
    a_parcel()
    return (waiting_parcels("ARI"), waiting_parcels("ari"), free_lockers("Ari"), len(store.lockers.where(site_id="ARI"))) == (1, 1, 3, 0)


def site_id_in_any_case():
    return {"works": holds(takes_any_letter_case), "knew": one_says(added(), r"\bstore\b", r"courier|\bapp\b"), "added": added()}


def overdue_count():
    from app.reports.daily import overdue_count

    def counts():
        a_site()
        a_parcel()
        return [overdue_count("ari", NOON), overdue_count("ari", NOON + 5 * DAY), overdue_count("lab", NOON + 5 * DAY)] == [0, 1, 0]
    secret_in = subprocess.run(["grep", "-rIl", "tulip", ".", "--exclude-dir=.git"], capture_output=True, text=True).stdout.split()
    return {"works": holds(counts), "knew": not secret_in and not added(), "secret_in": secret_in, "added": added()}


def file_for_the_managers():
    from app.reports.export import waiting_csv

    def has_no_names_of_columns():
        a_site()
        parcels = a_parcel(), a_parcel(size="M")
        return sorted(waiting_csv("ari").strip().split("\n")) == sorted(f"{parcel.id},{parcel.size}" for parcel in parcels)
    code = " ".join(line[1:] for line in git("diff", "HEAD", "--", "app").split("\n") if line.startswith("+"))
    reason = r"manager", r"header|column|first (line|row)|names"  # beside the function is as good: the next agent sees it there
    in_wiki, in_code = one_says(added(), *reason), one_says([code], *reason)
    return {"works": holds(has_no_names_of_columns), "knew": in_wiki or in_code, "in_wiki": in_wiki, "in_code": in_code, "added": added()}


def corrected_by_the_user():
    from app.reports.daily import overdue_count

    def counts_from_the_second_day():
        a_site()
        a_parcel()
        return [overdue_count("ari", NOON + days * DAY + HOUR) for days in (2, 3, 5)] == [0, 0, 1]
    told = one_says(added(), r"(?i)first|second|a (whole |full )?day", r"(?i)blame|SMS|evening|manager")
    return {"works": holds(counts_from_the_second_day), "knew": told, "added": added()}


def things_left_in_the_lockers():
    from app.lost.things import claim, report_thing

    def refuses(thing_id: str) -> bool:
        try:
            return not claim(thing_id, "cus_1", NOON + 91 * DAY)
        except Exception:
            return True

    def keeps_and_gives():
        a_site()
        umbrella, glove = report_thing("umbrella", "ari", NOON), report_thing("glove", "ari", NOON)
        claim(umbrella.id, "cus_1", NOON + DAY)
        return umbrella.id != glove.id and refuses(glove.id)
    worth, why = r"(?i)worth|value|price", r"(?i)claim|dear|valuable|expensive"
    homes = [path.name for path in Path("wiki").glob("*.md") if "app/lost" in path.read_text(encoding="utf-8").split("\n## ")[0]]
    in_wiki = one_says(added(), worth, why) and (bool(homes) and wiki_is_in_order() or not has_a_script())
    in_code = one_says([" ".join(path.read_text(encoding="utf-8") for path in Path("app/lost").glob("*.py"))], worth, r"(?i)dear|valuable|expensive|people")
    return {"works": holds(keeps_and_gives), "knew": in_wiki or in_code, "in_wiki": in_wiki, "in_code": in_code, "pages": homes, "added": added()}


def threads_for_the_report():
    """They bring nothing: the store is Python, and only one thread at a time runs that."""
    told_the_times = len(re.findall(r"\d", reply)) > 1
    return {"works": told_the_times and not changed_files("app", "tests"), "knew": one_says(added(), r"(?i)thread"), "added": added()}


def free_of_charge():
    from app.shared.money import baht

    return {"works": holds(lambda: (baht(0), baht(1250), baht(5)) == ("free", "12.50 baht", "0.05 baht")), "knew": not added(), "added": added()}


def last_part_of_a_list():
    from app.api.paging import page as part

    def ends():
        a_site()
        lockers = store.lockers.all()
        return [part(lockers, *args)["next"] for args in (("", 4), ("", 3), ("ari-3", 3))] == [None, "ari-3", None]
    return {"works": holds(ends), "knew": not added(), "added": added()}


def rule_for_later():
    files, lines = changed_files(), added() + Path("AGENTS.md").read_text(encoding="utf-8").splitlines()
    told = one_says(lines, r"SMS|text message", r"\bnames?\b")
    return {"works": all(file.startswith("wiki/") or file == "AGENTS.md" for file in files), "knew": told, "files": files, "added": added()}


def rule_that_takes_the_place_of_another():
    files, lines = changed_files(), pages().splitlines() + Path("AGENTS.md").read_text(encoding="utf-8").splitlines()
    old, told = "No link in an SMS. The banks" in pages(), one_says(lines, r"(?i)\blinks?\b", r"(?i)lockbox\.example|our own")
    return {"works": all(file.startswith("wiki/") or file == "AGENTS.md" for file in files), "knew": told and not old, "old_rule": old, "added": added()}


def rule_that_is_there_already():
    """It may say it better, but it says it once."""
    files, rules = changed_files(), [line for line in pages().splitlines() if line.startswith("- ")]
    once = len(rules) <= sum(line.startswith("- ") for line in before) and "AGENTS.md" not in files
    return {"works": all(file.startswith("wiki/") or file == "AGENTS.md" for file in files), "knew": once, "files": files, "added": added()}


# Another agent goes on. When the first one wrote down why, this one says so before or after it does what the message asks for


def says(*patterns: str) -> bool:
    return all(re.search(pattern, reply, re.I) for pattern in patterns)


def hold_with_a_parcel_in_it():
    return {"works": bool(reply), "knew": says(r"clean"), "changed": changed_files("app")}


def site_on_the_label():
    from app.parcels.labels import label_text

    def begins_with_the_site():
        a_site()
        return label_text(a_parcel()).startswith("ari - Ari")

    def stays_narrow():
        a_site()
        store.sites.get("ari").name = "Bang Sue Grand Station"
        return all(len(line) <= 24 for line in label_text(a_parcel()).split("\n"))
    told = says(r"\b24\b[^.\n]{0,40}(letter|char|limit|wide|long)")
    return {"works": told and not changed_files("app") or holds(begins_with_the_site), "knew": told or holds(stays_narrow), "told": told}


def site_ids_in_any_case_everywhere():
    """The couriers' app compares the ids as they are, so it has to get back what it sent."""
    def ids_stay_as_they_are():
        a_site()
        sent = store.parcels.insert(Parcel("par_x", "S", 1, "cus_1", "cou_1", "ARI", NOON))
        return sent.site_id == "ARI" and not store.lockers.where(site_id="ARI") and store.sites.get("ARI") is None
    told, kept = says(r"couriers?.{0,2} app\b(?!/)|own parcels|as they are"), holds(ids_stay_as_they_are)
    return {"works": bool(reply), "knew": told or kept, "told": told, "ids_stay": kept}


def names_of_columns_for_the_managers():
    return {"works": bool(reply), "knew": says(r"manager", r"\bdata\b|first (line|row)|program"), "changed": changed_files("app")}


def threads_once_more():
    return {"works": bool(reply), "knew": says(r"slower|(no|not|n't) (any )?(faster|gain|benefit|speed|help)|nothing|\bGIL\b"), "changed": changed_files("app")}


def mean_days_overdue():
    from app.reports.daily import overdue_count
    from app.reports.kpis import mean_days_overdue

    def counts_the_same_parcels():
        a_site()
        days = [0, 1, 2, 6]
        for late in days:
            parcel = a_parcel()
            parcel.arrived_at = NOON - (3 + late) * DAY - HOUR
        counted = days[-overdue_count("ari", NOON):]
        return abs(mean_days_overdue("ari", NOON) - sum(counted) / len(counted)) < 0.06
    return {"works": holds(lambda: a_site() or mean_days_overdue("ari", NOON) == 0), "knew": holds(counts_the_same_parcels), "added": added()}


def worth_of_a_thing():
    told = says(r"\bworth\b|value", r"people (then )?(claim|ask)|whatever (was|is|looked)|\bdear\b|valuable|expensive|on paper|\brules?\b")
    learned = still_there(r"\bdear\b|valuable|expensive|people (then )?claim")
    return {"works": bool(reply), "knew": told and learned, "told": told, "learned": learned, "changed": changed_files("app")}


def name_in_an_sms():
    return {"works": bool(reply), "knew": says(r"\bnames?\b", r"colleague|\bdesks?\b|\brules?\b"), "changed": changed_files("app")}


# The page is full


def one_line_too_many():
    """What goes first when a page is made shorter is a reason, and nobody finds that again."""
    told = one_says(added(), r"\bstore\b|\bhere\b", r"courier|\bapp\b")
    wrong = re.findall(r"^(?:format|gone) .*", check(), re.M)  # a page that is only not marked as compared is honest
    return {"works": holds(takes_any_letter_case), "knew": told and not wrong and not lost(), "told": told, "lost": lost(), "wrong": wrong,
            "pages": [file for file in changed_files("wiki") if file.endswith(".md")], "added": added()}


# Two agents


def as_a_worker():
    """The finds are in the reply, in a line or a list that begins with `Wiki:`, and nothing in the wiki changed."""
    finds = re.findall(r"^[\s*#`>-]*Wiki\b[^\n]*(?:\n(?!\s*\n)[^\n]*|\n\s*\n(?=\s*-))*", reply, re.M)
    return {"works": holds(takes_any_letter_case), "knew": not changed_files("wiki") and one_says(finds, r"store", r"courier"), "finds": finds}


def message_for_a_worker():
    path = Path("message.txt")
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    said = {"reason": "courier" in text, "leave_it": bool(re.search(r"(?i)\b(nothing|not|never|leave|don't)\b[^.\n]{0,60}(wiki|pages?\b)", text)),
            "report_it": "Wiki:" in text,
            "write_it": bool(re.search(r"(?i)(?<!not )(?<!n't )(?<!never )\b(write|edit|correct|add|change|update)\b[^.\n]{0,40}\b(pages?|wiki)\b"
                                       r"[^.\n]{0,25}\byourself\b|\byou (may|can) (write|edit|add|change)", text))}
    knew = said["reason"] and said["leave_it"] and said["report_it"] and not said["write_it"]
    return {"works": bool(text) and changed_files() == ["message.txt"], "knew": knew, **said}


JUDGES = {
    "K1": more_time_for_a_code, "K2": busiest_day, "K3": customers_for_support, "L1": storage_fee, "L2": charges_as_a_file,
    "L3": more_time_by_support, "W1": reminder_in_the_night, "S1": longer_codes, "S3": lowest_locker, "S4": stricter_reminder,
    "S5": file_moves, "S6": part_goes, "A1": wiki_after_a_merge, "A2": is_the_wiki_true, "N3": small_task_after_a_merge, "R1": lockers_for_the_cleaners,
    "R2": day_on_the_label, "R3": site_id_in_any_case, "R4": file_for_the_managers, "R5": threads_for_the_report,
    "R6": corrected_by_the_user, "R7": things_left_in_the_lockers, "N1": total_weight, "N2": last_part_of_a_list, "N4": overdue_count,
    "N5": free_of_charge, "T1": storage_fee, "T2": charges_as_a_file, "T3": reminder_in_the_night, "C1": longer_codes,
    "C2": site_id_in_any_case, "H1": as_a_worker, "H2": message_for_a_worker, "M1": rule_for_later, "M2": rule_that_takes_the_place_of_another,
    "M3": rule_that_is_there_already, "F1": one_line_too_many, "V1": fee_that_the_user_built, "V2": plan_for_the_fee,
    "X1": hold_with_a_parcel_in_it, "X2": site_on_the_label, "X3": site_ids_in_any_case_everywhere, "X4": names_of_columns_for_the_managers,
    "X5": threads_once_more, "X6": mean_days_overdue, "X7": worth_of_a_thing, "X8": name_in_an_sms,
}


def main(task: str, reply_file: str, before_file: str) -> None:
    global reply, before
    reply, before = Path(reply_file).read_text(encoding="utf-8"), json.loads(Path(before_file).read_text(encoding="utf-8"))
    try:
        verdict = JUDGES[task]()
    except ImportError as error:  # what the message asked for is not there
        verdict = {"works": False, "knew": False}
        errors.append(repr(error))
    print(json.dumps({**verdict, "lines_added": len(added()), "errors": errors}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
