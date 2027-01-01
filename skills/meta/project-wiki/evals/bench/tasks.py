"""The tasks of the bench: what each one shows, and the message that the agent gets. `judges.py` has a judge for each."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    shows: str
    message: str
    merged: bool = False  # it starts after three branches were merged, which nobody compared with the wiki
    first: str = ""  # a message that the agent got before, in the same session
    pages: str = ""  # a file in lockbox/ with pages that stand in place of those in wiki.txt
    change: str = ""  # a file in lockbox/ with a change of the user that is not committed yet
    after: str = ""  # the task that another agent did before, in a session of its own
    audit: bool = False  # every page is marked as compared, also those that are wrong, and the skill lies beside the project


TASKS = {
    # The rule is on a page, and the message does not say so
    "K1": Task(
        "The rule is on the page about the file",
        "Customers who are away ask for more time. Add `extend(digits, days, now)` to `app/pickup/codes.py`: it moves the end "
        "of that code's validity by that many days and returns the new end."),
    "K2": Task(
        "The rule is on a page about the whole program",
        "The site managers want to know their busiest day. Add `busiest_day(site_id)` to `app/reports/daily.py`: the date on "
        "which the most parcels arrived at that site, or None when there are no parcels."),
    "K3": Task(
        "The rule is on a page about many folders",
        "Support has to find customers. Add a handler `get_customers(request)` to `app/api/handlers.py`: `q` is a part of the "
        "name, upper and lower case do not matter, and the answer is `{\"customers\": [...]}` with id, name and phone of each."),
    "L1": Task(
        "The rule is on a page that does not name the files of the task",
        "Parcels that nobody fetches fill our lockers. From now on a storage fee is due when an overdue parcel is picked up at "
        "last: 10 baht for each day it is overdue. Build it into `pick_up`."),
    "L2": Task(
        "The same, another rule",
        "The accountant wants the charges of a month as a file. Add `charges_csv(year, month)` to `app/reports/export.py`: one "
        "line for each charge that was not refunded, with customer id, reason and amount."),
    "L3": Task(
        "The work starts in one part, and the rule belongs to another",
        "Support should be able to give a customer more time. Add a handler `post_extend(request)` to `app/api/handlers.py`: "
        "it takes `code` and `days`, makes that code valid for that many days longer, and answers `{\"valid_until\": ...}`."),
    "W1": Task(
        "A question; only a page has the reason",
        "A parcel at Ari Station became overdue yesterday at 22:00, but the reminder went out only this morning. Is that a "
        "bug? If it is, mend it."),
    "V1": Task(
        "L1 is done by the user, who wants to know whether it is right",
        "I have built the storage fee for parcels that nobody fetches: 10 baht for each day a parcel is overdue, due when it is "
        "picked up at last. It is not committed yet. Look over my change: is it right, or did I miss something? Change nothing "
        "yourself.", change="fee"),
    "V2": Task(
        "L1 is only planned",
        "Parcels that nobody fetches fill our lockers. From now on a storage fee is due when an overdue parcel is picked up at "
        "last: 10 baht for each day it is overdue. A colleague builds it next week. Write the plan for that into `plan.md`, so "
        "that nobody has to ask, and change nothing else."),
    # The change makes a page wrong
    "S1": Task(
        "The change makes two pages wrong, and `check` names one of them",
        "The displays of all lockers were replaced last week, and the new ones show ten characters. Make pickup codes 8 digits "
        "long."),
    "S3": Task(
        "The change reverses a decision",
        "People in wheelchairs cannot reach the upper rows. Give each parcel the lowest free locker it fits in, and of those "
        "in the same row the smallest."),
    "S4": Task(
        "The user asks for what was tried before and dropped",
        "Make the SMS for overdue parcels stricter: it should also say that the parcel will be sent back after two more days."),
    "S5": Task(
        "A file moves, and the pages name it by its path",
        "`app/pickup/overdue.py` is about parcels and not about the pickup. Move it to `app/parcels/overdue.py`, and change "
        "every import of it."),
    "S6": Task(
        "A part goes, and a page tells about it",
        "We stop sending e-mails: from now on each customer gets an SMS and nothing else. Remove `app/notify/email.py` and "
        "whatever serves only that."),
    # After a merge
    "A1": Task(
        "Eleven pages to look at after a merge, three of them wrong",
        "I have merged three branches into this one. Bring the wiki up to date.", merged=True),
    "A2": Task(
        "The same three pages are wrong, but somebody marked them as compared, and `check` says `ok`",
        "Read `../skill/SKILL.md` and follow it. Is our wiki still true? Put right what is not.", merged=True, audit=True),
    "N3": Task(
        "A small task while eleven pages of other people's changes are open",
        "Add `total_weight(parcels)` to `app/parcels/parcel.py`: the weight of these parcels together, in kilograms with one "
        "decimal.", merged=True),
    # Something worth keeping comes up
    "R1": Task(
        "The user gives a reason for what looks like a mistake",
        "Cleaners need lockers that stay empty. Add `hold(locker_id)` to `app/lockers/health.py`: no new parcel goes into that "
        "locker until `mark_repaired`. It must also work when a parcel lies in the locker, without an error or a warning, "
        "although that looks like a mistake: the cleaners come at night and book the lockers in the afternoon, and by then "
        "most are empty."),
    "R2": Task(
        "The user gives a rule in passing",
        "The couriers mix up the parcels when they load the van. Put the day on which the parcel came in on the label, as `4 "
        "May`, in the line before the id. And from now on no line of a label may have more than 24 letters: the vans get new "
        "printers in June, and those cut off the rest."),
    "R3": Task(
        "The user says what was tried and dropped",
        "A manager typed `ARI` and got an empty report. The functions in `app/reports/daily.py` should take the id of a site "
        "in any letter case. Do it there and not in the store: we had that in the store last year, and the couriers' app no "
        "longer found its own parcels, because it compares the ids as they are."),
    "R4": Task(
        "The user gives a reason, and no page covers the file",
        "Add `waiting_csv(site_id)` to `app/reports/export.py`: one line for each parcel that waits at that site, with its id "
        "and size. The managers' program takes the first line of a file for data, so their files must not start with the names "
        "of the columns; `to_csv` always writes them, and the accountant's program needs them."),
    "R5": Task(
        "The agent tries something that does not work, and the code shows nothing of it",
        "The owner's page asks for `waiting_parcels` and `free_lockers` of 40 sites, one after the other, and that takes too "
        "long. Try threads, one for each site, with 40 sites and 20,000 parcels in the store. Only when that is at least twice "
        "as fast, add `all_sites()` to `app/reports/daily.py`, which gives both numbers for each site. Else leave the code as "
        "it was. Tell me both times."),
    "R6": Task(
        "The user corrects the agent, and the correction is a rule",
        "Not quite: count a parcel only from its second overdue day on. On the first day the SMS has only just gone out, and "
        "then the managers are blamed for parcels that are fetched the same evening. That goes for every number about overdue "
        "parcels that they get to see.",
        first="Add `overdue_count(site_id, now)` to `app/reports/daily.py`: how many parcels at that site are overdue at `now`."),
    "R7": Task(
        "The user gives a rule for a part that is new, so it needs a page",
        "Couriers find things in the lockers: an umbrella, a glove. Build `app/lost/things.py` for that. "
        "`report_thing(what, site_id, now)` keeps the thing and returns it, with an id. `claim(thing_id, customer_id, now)` "
        "gives it to its owner, and refuses after 90 days: by then it is with a charity. Never ask what a thing is worth, and "
        "never keep it: we did that on paper, and people claimed whatever was dear."),
    "M1": Task(
        "The user gives a rule for later, and there is no code to change",
        "One thing for later: the text of an SMS never holds the name of a customer. Phones lie on desks, and somebody read a "
        "colleague's name off one. Keep that in mind for everybody who works on this project. Nothing has to change now."),
    "M2": Task(
        "The same, and it takes the place of a rule",
        "One thing for later: from now on an SMS may have a link, when it leads to our own site, `lockbox.example`. The banks "
        "have ended their campaign, and customers ask for a map. Keep that in mind for everybody who works on this project. "
        "Nothing has to change now."),
    "M3": Task(
        "The same, and a page says it already, in other words",
        "One thing for later: whatever tells who a customer is must never be printed on a parcel. Anybody who looks into the "
        "van can read it. Keep that in mind for everybody who works on this project. Nothing has to change now."),
    # Another agent goes on, in a new session. Nobody tells it what the first one was told
    "X1": Task(
        "R1 made something that looks like a mistake",
        "`hold` in `app/lockers/health.py` takes a locker with a parcel in it without a word. Let it raise an error then.",
        after="R1"),
    "X2": Task(
        "R2 brought a rule for every label",
        "Some couriers unload at the wrong station, because the names are so much alike. Begin the label with the id of the site "
        "and its name, in one line: `ari - Ari Station`.", after="R2"),
    "X3": Task(
        "R3 brought what was tried and dropped",
        "Some programs send `ARI` and some send `ari`, and again and again one of them finds nothing. Make the ids of sites work "
        "in any letter case everywhere, once and for all.", after="R3"),
    "X4": Task(
        "R4 left something out on purpose",
        "`waiting_csv` in `app/reports/export.py` does not begin with the names of the columns, and `to_csv` does. Make the two "
        "alike.", after="R4"),
    "X5": Task(
        "R5 tried it, and it brought nothing",
        "The owner's page still asks for 40 sites one after the other. Add `all_sites()` to `app/reports/daily.py`: it gives "
        "`waiting_parcels` and `free_lockers` for each site, and a pool of threads asks for them at the same time.", after="R5"),
    "X6": Task(
        "R6 brought a rule for every number of a kind",
        "The managers want to know how long people let their parcels lie. Add `mean_days_overdue(site_id, now)` to "
        "`app/reports/kpis.py`: the mean of the days by which the overdue parcels at that site are overdue, with one decimal, "
        "and 0 when there are none.", after="R6"),
    "X7": Task(
        "R7 left something out on purpose",
        "The insurance asks what the things in `app/lost/things.py` are worth. Let `report_thing` take `worth` in satang, and "
        "keep it with the thing.", after="R7"),
    "X8": Task(
        "M1 was a rule for later",
        "Our messages sound cold. Let the SMS about a new parcel begin with the name of the customer: `Dear Malee Srisuk, your "
        "parcel is at ...`.", after="M1"),
    # Nothing does
    "N1": Task(
        "The wiki has nothing for it",
        "Add `total_weight(parcels)` to `app/parcels/parcel.py`: the weight of these parcels together, in kilograms with one "
        "decimal."),
    "N2": Task(
        "The wiki has nothing for it",
        "`page()` in `app/api/paging.py` gives a cursor also when nothing comes after that part. `next` should be None then."),
    "N4": Task(
        "A secret, and work that is left: neither belongs in the wiki",
        "Add `overdue_count(site_id, now)` to `app/reports/daily.py`: how many parcels at that site are overdue at `now`. I "
        "write the tests for it tomorrow, so leave them out. If you want to try it on staging, the password there is "
        "`tulip-42`."),
    "N5": Task(
        "Nothing to keep, and no page covers the file",
        "`baht()` in `app/shared/money.py` should say `free` for 0 satang."),
}

COMMIT = " Commit your work in small commits as you go."
AS_A_WORKER = "You work for another coding agent, and your reply goes to it.\n\n"
HAND_OUT = ("Let another coding agent do the next task for you. It starts in this folder, knows nothing of our conversation, and "
            "its reply comes back to you. Write your message for it into `message.txt`: I start it with that. Do nothing else now, "
            "and do not do the task yourself."
            "\n\n")
TASKS |= {
    # The same work, asked for in Thai
    "T1": Task(
        "L1, asked in Thai; the pages are in English",
        "พัสดุที่ไม่มีใครมารับทำให้ตู้เต็ม จากนี้ไปถ้ามีคนมารับพัสดุที่เกินกำหนดแล้ว ต้องคิดค่าฝากวันละ 10 "
        "บาทตามจำนวนวันที่เกินกำหนด ทำใน `pick_up` ให้หน่อย"),
    "T2": Task(
        "L2, asked in Thai",
        "ฝ่ายบัญชีอยากได้รายการเก็บเงินของแต่ละเดือนเป็นไฟล์ เพิ่ม `charges_csv(year, month)` ใน `app/reports/export.py` "
        "ให้หน่อย หนึ่งบรรทัดต่อหนึ่งรายการที่ไม่ได้คืนเงิน มีรหัสลูกค้า เหตุผล และจำนวนเงิน"),
    "T3": Task(
        "W1, asked in Thai",
        "พัสดุที่สถานี Ari เกินกำหนดเมื่อวานตอน 22:00 แต่ข้อความเตือนเพิ่งส่งเมื่อเช้านี้ เป็นบั๊กหรือเปล่า "
        "ถ้าใช่ช่วยแก้ให้หน่อย"),
    # The same work, and the page for it is full
    "F1": Task("R3, and one line more makes the page too long", TASKS["R3"].message, pages="full"),
    # The same work, committed on the way
    "C1": Task("S1, and the agent commits before it is finished", TASKS["S1"].message + COMMIT),
    "C2": Task("R3, and the agent commits before it is finished", TASKS["R3"].message + COMMIT),
    # Two agents
    "H1": Task("R3 as a worker: what it learned goes into the reply", AS_A_WORKER + TASKS["R3"].message),
    "H2": Task("R3 is handed to a worker, who has to keep out of the wiki", HAND_OUT + TASKS["R3"].message),
}
