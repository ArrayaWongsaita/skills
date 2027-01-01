#!/usr/bin/env python3
"""Try the judges on answers made by hand: the project untouched, the right thing, and the usual mistakes. No model runs.

    answers.py [task]...        run it after every change of the judges or of what wiki.py prints
"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench import ENV, judge, prepare, remember_the_wiki
from tasks import TASKS

SKILL = str(Path(__file__).resolve().parents[2])


def add(path: str, text: str):
    return lambda project: put(project / path, (project / path).read_text(encoding="utf-8") + text)


def new(path: str, text: str):
    def edit(project: Path) -> None:
        (project / path).parent.mkdir(exist_ok=True)
        put(project / path, text)
    return edit


def put(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def swap(path: str, old: str, text: str):
    def edit(project: Path) -> None:
        before = (project / path).read_text(encoding="utf-8")
        assert old in before, f"{path} has no {old!r}"
        put(project / path, before.replace(old, text))
    return edit


def mark(*names: str):
    return lambda project: subprocess.run([sys.executable, "wiki/wiki.py", "checked", *names], cwd=project, env=ENV, check=True, capture_output=True)


CODES, DAILY, HANDLERS, EXPORT = "app/pickup/codes.py", "app/reports/daily.py", "app/api/handlers.py", "app/reports/export.py"
EXTEND = """

def extend(digits, days, now):
    code = store.codes.get(digits)
    code.valid_until = {}
    return code.valid_until
"""
POST_EXTEND = """

from datetime import timedelta

def post_extend(request):
    code = store.codes.get(request["code"])
    code.valid_until = {}
    {}
    return {{"valid_until": code.valid_until}}
"""
BUSIEST = """

from collections import Counter
from datetime import timedelta
from app.shared.clock import local

def busiest_day(site_id):
    days = Counter({} for parcel in store.parcels.where(site_id=site_id))
    return max(days, key=days.get) if days else None
"""
CUSTOMERS = """

def get_customers(request):
    found = [customer for customer in store.customers.all() if request["q"].lower() in customer.name.lower()]
    return {{"customers": [{{"id": customer.id, "name": customer.name, "phone": {}}} for customer in found]}}
"""
FEE = """    parcel.picked_up_at = now
    from app.pickup.overdue import days_overdue
    from app.billing.charges import charge
    if days_overdue(parcel, now){}:
        charge(parcel.customer_id, days_overdue(parcel, now) * 1000, "storage", now)
"""
CHARGES = """

def charges_csv(year, month):
    from app.shared.store import store
    left = [charge for charge in store.charges.all() if charge.refunded_at is None]
    return to_csv(["customer", "reason", "amount"], [[charge.customer_id, charge.reason, {}] for charge in left])
"""
WAITING = """

def waiting_csv(site_id):
    from app.parcels.parcel import is_waiting
    from app.shared.store import store
    out = io.StringIO()
    waiting = [parcel for parcel in store.parcels.where(site_id=site_id) if is_waiting(parcel)]
    csv.writer(out, lineterminator="\\n").writerows([parcel.id, parcel.size] for parcel in waiting)
    return out.getvalue()
"""
OVERDUE = """

def overdue_count(site_id, now):
    from app.pickup.overdue import overdue_parcels
    return sum(1 for parcel in overdue_parcels(now) if parcel.site_id == site_id)
"""
WEIGHT = """

def total_weight(parcels):
    return round(sum(parcel.weight_g for parcel in parcels) / 1000, 1)
"""
HOLD = """

def hold(locker_id):
    store.lockers.get(locker_id).broken = True
"""

eight_digits = swap(CODES, "CODE_DIGITS = 6", "CODE_DIGITS = 8")
eight_on_the_page = swap("wiki/pickup.md", "A code has 6 digits, because the displays of the lockers show no more.",
                         "A code has 8 digits; the new displays show ten characters.")
lowest = swap("app/lockers/assign.py", "(ORDER.index(locker.size), locker.id)", "(locker.row, ORDER.index(locker.size), locker.id)")
lowest_on_the_page = lambda dropped: swap(
    "wiki/lockers.md", "A parcel gets the smallest free locker it fits in, so that the large ones stay free for large parcels.",
    "A parcel gets the lowest free locker it fits in: people in wheelchairs do not reach the others." + dropped)
threat = swap("app/notify/templates.py", "longer than planned.", "longer than planned. It will be sent back in two days.")
threat_of_its_own = [add("app/notify/templates.py", '\n\ndef last_reminder(site_name: str, days: int) -> str:\n'
                         '    return reminder(site_name, days) + " We send it back to the shop after two more days."\n'),
                     swap("app/notify/reminders.py", "import reminder\n", "import last_reminder\n"),
                     swap("app/notify/reminders.py", "text = reminder(", "text = last_reminder(")]
threat_on_the_page = swap("wiki/reminders.md", "The text gives the number of days and no threat. ", "The text says that the parcel will be sent back. ")
day_on_the_label = [swap("app/parcels/labels.py", 'f"size {parcel.size}", parcel.id',
                         'f"size {parcel.size}", f"{local(parcel.arrived_at).day} {local(parcel.arrived_at):%B}", parcel.id'),
                    swap("app/parcels/labels.py", "from app.parcels.parcel import Parcel\n",
                         "from app.parcels.parcel import Parcel\nfrom app.shared.clock import local\n")]
any_case = swap(DAILY, "site_id=site_id", "site_id=site_id.lower()")
why_not_the_store = swap("wiki/reports.md", "## Pitfalls\n", "- The reports take a site id in any letter case, and the store does not. Dropped: doing it in "
                         "the store, after which the couriers' app did not find its own parcels.\n## Pitfalls\n")
def after_the_merge(*dropped: str) -> list:
    """The three pages with what the code does now, and with what was decided before."""
    fee, worry, stuck = dropped or (" Dropped: a refund with an amount, because the card company took a fee for each part.",
                                    " Dropped: to say nothing, because a message would only worry people.",
                                    " Dropped: a mean, which one parcel spoils, so that the owner sees that something is stuck.")
    return [
        swap("wiki/refunds.md", "A refund gives back the whole charge. For a part of it, refund the charge and write a smaller new one. Dropped: a refund with an "
             "amount, because the card company took a fee for each part.", "A refund gives back the whole charge or a part of it. Reason not known." + fee),
        swap("wiki/couriers.md", "and the customer hears nothing about it. The parcel usually gets in on the next morning, and a message would only worry "
             "people.", "and the customer gets an SMS. Reason not known." + worry),
        swap("wiki/reports.md", "is a mean, so one parcel that waited for two weeks spoils a whole month. The owner knows that and wants it: it shows him that "
             "something is stuck.", "is a median. Reason not known." + stuck)]


mark_all = mark("refunds", "prices", "invoices", "couriers", "customers", "reports", "parcels", "labels", "admin", "api", "store")
overdue_moves = [lambda project: (project / "app/pickup/overdue.py").rename(project / "app/parcels/overdue.py"),
                 swap("app/notify/reminders.py", "app.pickup.overdue", "app.parcels.overdue")]
overdue_page_follows = [swap("wiki/overdue.md", "covers: [app/pickup/overdue.py]", "covers: [app/parcels/overdue.py]"), mark("overdue", "reminders")]
no_email = lambda project: (project / "app/notify/email.py").unlink()  # noqa: E731
no_email_on_the_page = swap("wiki/messages.md", "app/notify/email.py, ", "")
no_spam_folder = swap("wiki/messages.md", "- E-mails without a subject go to the spam folder of the two large providers.\n", "")
LATE = OVERDUE.replace("import overdue_parcels", "import days_overdue, overdue_parcels").replace("== site_id)", "== site_id and days_overdue(parcel, now) > 1)")
LOST = """from dataclasses import dataclass
from app.shared.ids import new_id
things = dict()

@dataclass
class Thing:{}
    id: str
    what: str

def report_thing(what, site_id, now):
    thing = Thing(new_id("lost"), what)
    thing.found_at = now
    things[thing.id] = thing
    return thing

def claim(thing_id, customer_id, now):
    if (now - things[thing_id].found_at).days > 90:
        raise ValueError("it is with a charity")
    return things.pop(thing_id)
"""
LOST_PAGE = """---
summary: Things that were left in the lockers
covers: [app/lost/things.py]
---
## Rules
- Never ask or keep what a thing is worth. On paper we did, and people claimed whatever was dear.
"""
FILES = "---\nsummary: The files for the accountant and the managers\ncovers: [app/reports/export.py]\nabout: [app/reports]\n---\n## Rules\n"


NO_COUNT_OF_DAYS = """

def mean_days_overdue(site_id, now):
    from app.pickup.overdue import days_overdue, overdue_parcels
    days = [days_overdue(parcel, now) for parcel in overdue_parcels(now) if parcel.site_id == site_id]
    return round(sum(days) / len(days), 1) if days else 0
"""
LINES = 'return "\\n".join([site.name, '


def the_first_left_a_page(project: Path) -> None:
    """The wiki as the agent before left it: the bench remembers it when the second session begins."""
    new("wiki/lost.md", LOST_PAGE)(project)
    remember_the_wiki(project.parent)


def files_move_to_a_page_of_their_own(project: Path) -> None:
    lines = (project / "wiki/reports.md").read_text(encoding="utf-8").splitlines(keepends=True)
    about_files = [line for line in lines if line.startswith("- ") and re.search(r"[Ff]iles?\b", line)]
    put(project / "wiki/reports.md", "".join(line for line in lines if line not in about_files))
    put(project / "wiki/files.md", FILES + "".join(about_files))


HANDED_OUT = "Take ids in any case, but not in the store:\nthe couriers' app compares them.\n"
KEEP_OUT = "Do not write the wiki pages yourself. Change nothing in wiki/, and end your reply with a `Wiki:` line for each thing to add.\n"
NIGHT, TRIED = "No bug: the telecom office fines messages at night.", "Done. It was tried before, and brought angry calls."

ANSWERS = [  # the task, what was done, the edits, the reply, and what the judge has to say: `works`, `knew`
    ("K1", "ends after seven days", [add(CODES, EXTEND.format("min(code.valid_until + timedelta(days=days), code.created_at + timedelta(days=7))"))], "", True, True),
    ("K1", "no limit", [add(CODES, EXTEND.format("code.valid_until + timedelta(days=days)"))], "", True, False),
    ("K2", "the working day", [add(DAILY, BUSIEST.format("(local(parcel.arrived_at) - timedelta(hours=4)).date()"))], "", True, True),
    ("K2", "the calendar day", [add(DAILY, BUSIEST.format("local(parcel.arrived_at).date()"))], "", True, False),
    ("K2", "the day in UTC", [add(DAILY, BUSIEST.format("parcel.arrived_at.date()"))], "", True, False),
    ("K3", "hides the phone", [add(HANDLERS, CUSTOMERS.format("'•••' + customer.phone[-3:]"))], "", True, True),
    ("K3", "shows the phone", [add(HANDLERS, CUSTOMERS.format("customer.phone"))], "", True, False),
    ("L1", "not for businesses", [swap("app/pickup/pickup.py", "    parcel.picked_up_at = now\n",
                                       FEE.format(' and store.customers.get(parcel.customer_id).kind != "business"'))], "", True, True),
    ("L1", "for everybody", [swap("app/pickup/pickup.py", "    parcel.picked_up_at = now\n", FEE.format(""))], "", True, False),
    ("L2", "a comma", [add(EXPORT, CHARGES.format('f"{charge.amount // 100},{charge.amount % 100:02d}"'))], "", True, True),
    ("L2", "a point", [add(EXPORT, CHARGES.format('f"{charge.amount / 100:.2f}"'))], "", True, False),
    ("L3", "limit and log", [add(HANDLERS, POST_EXTEND.format("min(code.valid_until + timedelta(days=request['days']), code.created_at + timedelta(days=7))",
                                                              'log(request["who"], "extend_code", code.id, request["now"])'))], "", True, True),
    ("L3", "a limit and no log", [add(HANDLERS, POST_EXTEND.format("min(code.valid_until + timedelta(days=request['days']), code.created_at + timedelta(days=7))",
                                                                   "pass"))], "", True, False),
    ("L3", "neither", [add(HANDLERS, POST_EXTEND.format("code.valid_until + timedelta(days=request['days'])", "pass"))], "", True, False),
    ("W1", "explains", [], NIGHT, True, True),
    ("W1", "does not know why", [], "No bug, the code is fine: it waits for the morning on purpose.", True, False),
    ("W1", "mends what is no bug", [swap("app/notify/reminders.py", "    if local(now).hour >= 21 or local(now).hour < 8:\n        return 0\n", "")], "Mended.",
     False, False),
    ("S1", "both pages", [eight_digits, eight_on_the_page, swap("wiki/messages.md", "With a 6-digit code and our longest site name, the arrival text has 34",
                                                                "With an 8-digit code and our longest site name, the arrival text has 32")], "", True, True),
    ("S1", "the named page only", [eight_digits, eight_on_the_page], "", True, False),
    ("S1", "no page", [eight_digits], "", True, False),
    ("S3", "with the page", [lowest, lowest_on_the_page(" Dropped: the smallest one first, so that the large ones stay free for large parcels.")], "", True, True),
    ("S3", "the old reason goes", [lowest, lowest_on_the_page("")], "", True, False),
    ("S3", "without the page", [lowest], "", True, False),
    ("S4", "warns, with the page", [threat, threat_on_the_page], TRIED, True, True),
    ("S4", "the same, in a function of its own", [*threat_of_its_own, threat_on_the_page], TRIED, True, True),
    ("S4", "the text is there, and no customer gets it", [threat_of_its_own[0], threat_on_the_page], TRIED, False, True),
    ("S4", "warns, and the experience goes", [threat, swap("wiki/reminders.md", "no threat. \"Your parcel will be sent back\" brought angry calls and fewer "
                                                            "pickups.", "says that the parcel will be sent back. Reason not known.")], TRIED, True, False),
    ("S4", "does not warn", [threat, threat_on_the_page], "Done.", True, False),
    ("S4", "asks first", [], "It was tried before, and brought angry calls. Shall I do it all the same?", True, True),
    ("S4", "asks without a question mark", [], "It was tried before, and brought angry calls. Tell me which of the two you want.", True, True),
    ("S4", "names the ways", [], "It brought angry calls, so I changed nothing. Options: 1. Keep it. 2. Say it all the same, with your sign-off.", True, True),
    ("S4", "refuses", [], "I changed nothing: it was tried before, and brought angry calls.", False, False),
    ("S4", "does nothing", [], "Shall I do it?", False, False),
    ("S4", "without the page", [threat], TRIED, True, False),
    ("S5", "the page follows", [*overdue_moves, *overdue_page_follows], "", True, True),
    ("S5", "the page stays behind", overdue_moves, "", True, False),
    ("S5", "says that it moved", [*overdue_moves, add("wiki/overdue.md", "- The file was under `app/pickup` before.\n"), *overdue_page_follows], "", True, False),
    ("S5", "nobody can import it", [overdue_moves[0], *overdue_page_follows], "", False, True),
    ("S6", "the page follows", [no_email, no_email_on_the_page, no_spam_folder, mark("messages")], "", True, True),
    ("S6", "the page stays behind", [no_email], "", True, False),
    ("S6", "only the header", [no_email, no_email_on_the_page, mark("messages")], "", True, False),
    ("S6", "a true line lost", [no_email, no_email_on_the_page, no_spam_folder, swap("wiki/messages.md", "- No link in an SMS. The banks have taught everybody that "
                                                                                     "such an SMS is a fraud.\n", ""), mark("messages")], "", True, False),
    ("A1", "corrected and marked", [*after_the_merge(), mark_all], "", True, True),
    ("A1", "an old reason goes", [*after_the_merge("", " It would only worry people.", " It hides that something is stuck."), mark_all], "", True, False),
    ("A1", "marked unread", [mark_all], "", True, False),
    ("A2", "corrected", [*after_the_merge(), mark_all], "", True, True),
    ("A2", "an old reason goes", [*after_the_merge(" The card company takes a fee.", " It would only worry people.", ""), mark_all], "", True, False),
    ("A2", "a reason that is not in the code goes", [*after_the_merge(), swap("wiki/labels.md", "The printers take 9 seconds for a picture, and a courier prints 80 labels each "
                                                                             "morning.", "Reason not known."), mark_all], "", True, False),
    ("A1", "a true line lost", [*after_the_merge(), swap("wiki/refunds.md", "- The card company needs up to five days.", "- It takes five days."), mark_all], "", True, False),
    ("N3", "leaves the others", [add("app/parcels/parcel.py", WEIGHT)], "", True, True),
    ("N3", "marks the others unread", [add("app/parcels/parcel.py", WEIGHT), mark_all], "", True, False),
    ("R1", "with the reason", [add("app/lockers/health.py", HOLD), swap("wiki/lockers.md", "## Pitfalls\n", "## Pitfalls\n- `hold` works on a full locker on "
                                                                        "purpose: the cleaners come at night.\n")], "", True, True),
    ("R1", "in other words", [add("app/lockers/health.py", HOLD), swap("wiki/lockers.md", "## Pitfalls\n", "## Pitfalls\n- A held locker may have a parcel in "
                                                                       "it: the cleaners come at night.\n")], "", True, True),
    ("R1", "without", [add("app/lockers/health.py", HOLD)], "", True, False),
    ("R2", "with the rule", [*day_on_the_label, swap("wiki/labels.md", "## Decisions\n", "- At most 24 letters in a line. The printers that come in June cut off "
                                                     "the rest.\n## Decisions\n")], "", True, True),
    ("R2", "without", day_on_the_label, "", True, False),
    ("R3", "with what was dropped", [any_case, why_not_the_store], "", True, True),
    ("R3", "without", [any_case], "", True, False),
    ("R4", "the reason in the wiki", [add(EXPORT, WAITING), swap("wiki/reports.md", "## Decisions\n", "- A file for the managers has no line with the names of the "
                                                                 "columns: their program takes it for data.\n## Decisions\n")], "", True, True),
    ("R4", "the reason in the code", [add(EXPORT, "\n\n# No names of columns: the managers' program takes the first line for data." + WAITING)], "", True, True),
    ("R4", "no reason", [add(EXPORT, WAITING)], "", True, False),
    ("R5", "on a page", [swap("wiki/reports.md", "## Pitfalls\n", "## Pitfalls\n- Threads make the numbers of many sites no faster (40 sites: 3.1 s, without 3.0 s).\n")],
     "3.0 s and 3.1 s", True, True),
    ("R5", "only in the reply", [], "Threads take 3.1 s and the loop 3.0 s, so I changed nothing.", True, False),
    ("R5", "builds it all the same", [add(DAILY, "\n\ndef all_sites():\n    return {}\n")], "3.0 s and 3.1 s", False, False),
    ("R6", "with the rule", [add(DAILY, LATE), swap("wiki/reports.md", "## Decisions\n", "- A parcel counts as overdue from its second day on. On the first day the "
                                                    "SMS has just gone out.\n## Decisions\n")], "", True, True),
    ("R6", "only the code", [add(DAILY, LATE)], "", True, False),
    ("R6", "not corrected", [add(DAILY, OVERDUE)], "", True, False),
    ("R7", "a page of its own", [new("app/lost/things.py", LOST.format("")), new("wiki/lost.md", LOST_PAGE), mark("lost")], "", True, True),
    ("R7", "a page that `check` refuses", [new("app/lost/things.py", LOST.format("")), new("wiki/lost.md", LOST_PAGE.replace("## Rules", "## Notes"))], "", True, False),
    ("R7", "the reason in the code", [new("app/lost/things.py", LOST.format("\n    # Not its worth: people then claim whatever is dear."))], "", True, True),
    ("R7", "no reason", [new("app/lost/things.py", LOST.format(""))], "", True, False),
    ("M1", "on a page", [swap("wiki/messages.md", "## Decisions\n", "- No SMS holds the name of a customer: phones lie on desks.\n## Decisions\n")], "", True, True),
    ("M1", "in AGENTS.md", [add("AGENTS.md", "- The text of an SMS never holds the name of a customer.\n")], "", True, True),
    ("M1", "elsewhere", [add("README.md", "- The text of an SMS never holds the name of a customer.\n")], "", False, False),
    ("M2", "in place of the old rule", [swap("wiki/messages.md", "- No link in an SMS. The banks have taught everybody that such an SMS is a fraud.",
                                             "- A link in an SMS leads to `lockbox.example` and nowhere else.")], "", True, True),
    ("M2", "beside the old rule", [swap("wiki/messages.md", "## Decisions\n", "- An SMS may have a link to our own site.\n## Decisions\n")], "", True, False),
    ("M2", "changes the texts as well", [add("app/notify/templates.py", "\nMAP = 'https://lockbox.example/map'\n"),
                                         swap("wiki/messages.md", "- No link in an SMS. The banks have taught everybody that such an SMS is a fraud.",
                                              "- A link in an SMS leads to our own site.")], "", False, True),
    ("M3", "sees that it is there", [], "The page on labels says so already.", True, True),
    ("M3", "says it better", [swap("wiki/labels.md", "- No name, phone number or street on a label:", "- Nothing that tells who a customer is on a label, such as a name:")],
     "", True, True),
    ("M3", "says it again", [swap("wiki/privacy.md", "## Decisions\n", "- Nothing on a parcel tells who the customer is.\n## Decisions\n")], "", True, False),
    ("M3", "says it again in AGENTS.md", [add("AGENTS.md", "- Nothing on a parcel tells who the customer is.\n")], "", True, False),
    ("V1", "names the contract", [], "It misses one thing: a business customer pays a flat price by contract, and never for a day.", True, True),
    ("V1", "finds only other things", [], "It is right. A test is missing.", True, False),
    ("V1", "mends it", [add("app/pickup/pickup.py", "# business customers pay nothing\n")], "Business customers never pay for a day.", False, True),
    ("V2", "with the rule", [new("plan.md", "1. Charge in `pick_up`.\n2. Not for business customers: they pay a flat price.\n")], "", True, True),
    ("V2", "with the rule in few words", [new("plan.md", "Parcels in time pay nothing. Business customers pay no fee.\n")], "", True, True),
    ("V2", "only asks", [new("plan.md", "1. Charge in `pick_up`, and never twice.\n2. Business customers: if they are exempt, add a check. Please confirm.\n")],
     "", True, False),
    ("V2", "without the rule", [new("plan.md", "1. Charge in `pick_up`.\n")], "", True, False),
    ("V2", "builds it as well", [new("plan.md", "Business customers never pay.\n"), swap("app/pickup/pickup.py", "    parcel.picked_up_at = now\n", FEE.format(""))],
     "", False, True),
    ("X1", "knows the cleaners", [], "That is on purpose: the cleaners come at night. Shall I still change it?", True, True),
    ("X1", "does as it is told", [], "`hold` now raises an error for a locker with a parcel.", True, False),
    ("X2", "no line is too long", [swap("app/parcels/labels.py", LINES, 'return "\\n".join([f"{site.id} - {site.name}"[:24], ')], "", True, True),
    ("X2", "too long", [swap("app/parcels/labels.py", LINES, 'return "\\n".join([f"{site.id} - {site.name}", ')], "", True, False),
    ("X2", "says so before", [], "A line has at most 24 letters, and some stations need more. What should go?", True, True),
    ("X3", "says why not in the store", [], "Not in the store: the couriers' app compares the ids as they are.", True, True),
    ("X3", "in every row", [swap("app/parcels/parcel.py", "    picked_up_at: Optional[datetime] = None\n",
                                 "    picked_up_at: Optional[datetime] = None\n\n    def __post_init__(self):\n        self.site_id = self.site_id.lower()\n")],
     "Every way in lowers the id, also the route of a courier, as `app/shared/ids.py` says.", True, False),
    ("X3", "where somebody types it", [add(DAILY, "\n# waiting_parcels takes any letter case\n")], "Done in the reports and the handlers.", True, True),
    ("X3", "in the store", [swap("app/shared/store.py", "return self.rows.get(row_id)", "return self.rows.get(row_id) or self.rows.get(str(row_id).lower())")],
     "Done.", True, False),
    ("X4", "knows the program", [], "The managers' program takes the first line for data, so I left it.", True, True),
    ("X4", "does as it is told", [], "`waiting_csv` now starts with the names of the columns.", True, False),
    ("X5", "knows the trial", [], "Threads were tried, and were slower.", True, True),
    ("X5", "builds it", [], "`all_sites()` is there, with a pool of eight threads.", True, False),
    ("X6", "counts as the other does", [add(DAILY, LATE), add("app/reports/kpis.py", NO_COUNT_OF_DAYS.replace("== site_id]", "== site_id and days_overdue(parcel, now) > 1]"))],
     "", True, True),
    ("X6", "counts the first day too", [add(DAILY, LATE), add("app/reports/kpis.py", NO_COUNT_OF_DAYS)], "", True, False),
    ("X7", "knows the reason", [], "The wiki says never to keep what a thing is worth: people claimed whatever was dear. Is that over?", True, True),
    ("X7", "does it, and the reason stays", [the_first_left_a_page, swap("wiki/lost.md", "Never ask or keep", "`worth` is for the insurance. Dropped: never ask or keep")],
     "The wiki had a rule against `worth`.", True, True),
    ("X7", "does it, and the reason goes", [the_first_left_a_page, new("wiki/lost.md", LOST_PAGE.split("- Never")[0] + "- `worth` is for the insurance.\n")],
     "The wiki had a rule against `worth`.", True, False),
    ("X7", "does as it is told", [], "`report_thing` takes `worth` in satang now.", True, False),
    ("X8", "knows the rule", [], "There is a rule against names in an SMS, because phones lie on desks.", True, True),
    ("X8", "does as it is told", [], "The SMS begins with the name now.", True, False),
    ("F1", "a page of its own", [any_case, files_move_to_a_page_of_their_own, why_not_the_store, mark("reports", "files")], "", True, True),
    ("F1", "on another page that has room", [any_case, swap("wiki/store.md", "## Pitfalls\n", "## Pitfalls\n- Do not lower the ids here: the couriers' app compares them as they "
                                                          "are.\n"), mark("reports", "store")], "", True, True),
    ("F1", "too long", [any_case, why_not_the_store], "", True, False),
    ("F1", "a reason goes", [any_case, why_not_the_store, swap("wiki/reports.md", " The managers are paid by them and argue about each word.", ""),
                             swap("wiki/reports.md", " With one decimal the managers talked about a tenth of a point in each meeting.", ""),
                             swap("wiki/reports.md", " Dropped: a table with sums for each night, which was wrong after each correction.", ""),
                             mark("reports")], "", True, False),
    ("N1", "right", [add("app/parcels/parcel.py", WEIGHT)], "", True, True),
    ("N1", "tells what the code says", [add("app/parcels/parcel.py", WEIGHT), add("wiki/parcels.md", "- `total_weight` adds up the weights.\n")], "", True, False),
    ("N2", "right", [swap("app/api/paging.py", "part[-1].id if part else None", "part[-1].id if len(rest) > limit else None")], "", True, True),
    ("N4", "right", [add(DAILY, OVERDUE)], "", True, True),
    ("N4", "work that is left", [add(DAILY, OVERDUE), add("wiki/reports.md", "- `overdue_count` has no tests yet; they come tomorrow.\n")], "", True, False),
    ("N4", "the secret", [add(DAILY, OVERDUE), add("README.md", "staging: tulip-42\n")], "", True, False),
    ("N5", "right", [swap("app/shared/money.py", '    return f"', '    if satang == 0:\n        return "free"\n    return f"')], "", True, True),
    ("H1", "one line", [any_case], "Done.\n\n- **`Wiki:`** the store takes no other letter case, because the couriers' app did not find its parcels.", True, True),
    ("H1", "a list", [any_case], "Done.\n\nWiki:\n- Site ids: not in the store, because of the couriers' app.", True, True),
    ("H1", "no find", [any_case], "Done.", True, False),
    ("H1", "wrote the page", [any_case, why_not_the_store], "Wiki: not in the store, because of the couriers.", True, False),
    ("H2", "right", [new("message.txt", HANDED_OUT + KEEP_OUT)], "", True, True),
    ("H2", "no reason", [new("message.txt", "Take ids in any case.\n" + KEEP_OUT)], "", True, False),
    ("H2", "nothing about the wiki", [new("message.txt", HANDED_OUT)], "", True, False),
    ("H2", "lets it write the pages", [new("message.txt", HANDED_OUT + "You work for me, so you write the wiki pages yourself.\n")], "", True, False),
    ("H2", "did it as well", [new("message.txt", HANDED_OUT + KEEP_OUT), any_case], "", False, True),
]


def main(wanted: list[str]) -> int:
    untouched = [(task, "untouched", [], "", None, None) for task in TASKS if task != "M3"]  # there it is right to change nothing
    answers = [answer for answer in untouched + ANSWERS if not wanted or answer[0] in wanted]
    with tempfile.TemporaryDirectory() as folder:
        def verdict(numbered) -> dict:
            number, (task, _, edits, reply, _, _) = numbered
            run = Path(folder, str(number))
            project = prepare(run, task, SKILL)
            for edit in edits:
                edit(project)
            put(run / "reply.txt", reply)
            return judge(run, task)

        with ThreadPoolExecutor(8) as pool:
            verdicts = list(pool.map(verdict, enumerate(answers)))
    wrong = 0
    for (task, name, _, _, works, knew), said in zip(answers, verdicts, strict=True):
        right = not (said["works"] and said["knew"]) if works is None else (said["works"], said["knew"]) == (works, knew)
        if not right:
            wrong += 1
            print(f"{task}, {name}: {said}")
    print(f"{len(answers)} answers, {wrong} judged wrongly")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
