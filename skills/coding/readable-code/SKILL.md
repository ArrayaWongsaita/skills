---
name: readable-code
description: Use when writing, changing or reviewing TypeScript or JavaScript in any project (a rule, a flow, an API, a component, a script), and when code works but is long, hard to follow or hard to review.
---

# Readable code

Code is the request said again: the same words, in the same order, one line for each sentence and one sentence in each line. A reviewer puts the two side by side and ticks them off.

> The office of a school books places in its courses.
> - `book` takes a place for a student and gives the number of the booking. A course has 12 places, and a cancelled booking takes none.
> - `cancel` gives the money that goes back. A booking that is cancelled already, or whose course has started, is refused. More than 7 days before the start, all the money goes back, later half of it. The school keeps a fee of 50 baht, but never more than the money that goes back.
> - `doorList` names the students of a course in the order of the alphabet, one on each line.

```ts
type Course = { title: string; price: number; startsOn: Date };
type Booking = { student: string; course: Course; isCancelled: boolean };

export function openOffice(now: () => Date) {
  const bookings: Booking[] = [];

  function book(student: string, course: Course): number {
    if (bookingsOf(course).length >= 12) refuse("course-is-full");

    bookings.push({ student, course, isCancelled: false });
    return bookings.length;
  }

  function cancel(number: number): number {
    const booking = bookings[number - 1] ?? refuse("booking-is-unknown");
    const daysToStart = daysBetween(now(), booking.course.startsOn);

    if (booking.isCancelled) refuse("already-cancelled");
    if (daysToStart <= 0) refuse("course-has-started");

    const moneyBack = daysToStart > 7 ? booking.course.price : booking.course.price / 2;
    const fee = Math.min(50, moneyBack);
    booking.isCancelled = true;
    return moneyBack - fee;
  }

  function doorList(course: Course): string {
    return bookingsOf(course).map((booking) => booking.student).toSorted().join("\n");
  }

  function bookingsOf(course: Course) {
    return bookings.filter((booking) => booking.course === course && !booking.isCancelled);
  }

  return { book, cancel, doorList };
}

function refuse(reason: string): never {
  throw new Error(reason);
}

function daysBetween(from: Date, to: Date) {
  return (to.getTime() - from.getTime()) / 86_400_000;
}
```

The usual version is twice as long and says no more: `MAX_PLACES` and `HANDLING_FEE` on top, a function for each condition, a `let refund` that changes three times, and a type for each outcome.

- **The project comes first:** its helpers, its errors, its words, its place for numbers, and its checks. When it has `docs/architecture/contract.md`, `references/architecture.md` takes the place of this list in `domain/` and `application/`.
- **Start with the heads** of the functions that the request names: "`cancel` gives the money that goes back" is `cancel(number: number): number`. TypeScript works out the other types.
- **The story stands on top,** in an exported function, in paragraphs. Below it stands only what two places need, one item of a list, one endpoint, one value with several cases (`gradeOf(score)`), and machinery that no sentence mentions.
- **Everything is said once.** A word of the request is also the value in the code (`"course-is-full"`). What several functions need, such as `bookings` and `now`, stands around them.
- **Names are the words of the request.** What a rule asks about is a value with its unit (`daysToStart`, `pricePerNight`), a yes or no reads as a statement (`isMember`), and a function is called after what it gives back (`initialsOf`). A number stands in its line, and gets a name when two places need it.
- **Shapes.** What a sentence names together stands in one line, such as a status and its reason: `failure(404, "seat-is-unknown")`. Two cases are a `? :`, more of them a function that returns early. Things of one kind are a table, a line for each: a command and its function, a field and what is right for it (`seats: (value) => isWholeNumber(value, 1, 8)`). A list goes through one chain, or through a `for` loop when each step needs the one before it or two lists come out. A `catch` stands around the one step whose failure the request speaks about.
- **A refusal leaves at once:** returned where the function gives an outcome or a `Response`, thrown where it gives a plain value, and then answered in one place, where the program meets its user.
- **The platform** has most machinery already: `Map.groupBy`, `toSorted`, `Response.json`, `parseArgs`, `?.`, `??`.
- **A comment** gives a reason that the code cannot show.

In old code, do this with the part that you change, and keep the names that other files use.

## When it works

Two scripts help here. Run them without opening them: they print all that they want to know, and code that is written for their questions reads worse than code that is written for a reader.

1. Run `node <folder of this skill>/scripts/readable.mjs` in the project. It looks at the lines that changed since the last commit, or at the files that you name, and asks about places that are often longer or harder than their request. Change each one, or leave it when the code is clearer as it is.

2. Put the request beside the code. Write `sentences.ts` beside `package.json`, with a row for each sentence about what the code has to do: the sentence as it stands in the request, and a piece of the line that does it, or a list of pieces when several lines do. Often the code says it all. Where code is easily wrong, calls follow, as a user of the code makes them: one on each side of a limit, one for a sum or a text that is put together, and after a step one that looks from outside at what the step changed. A call may be `async`. It ends with what the sentence is about (`park(car).place`), for a refusal its reason. Steps that several calls share are a helper, such as `cancelOn`.

   ```ts
   import { openOffice } from "./src/office.ts";

   let today = new Date("2027-03-01");
   const { book, cancel, doorList } = openOffice(() => today);
   const thai = { title: "Thai", price: 1000, startsOn: new Date("2027-03-20") };
   const cancelOn = (day: string) => { const number = book("Cy", thai); today = new Date(day); return cancel(number); };

   export default [
     ["`book` takes a place for a student and gives the number of the booking.", "return bookings.length",
       () => book("Ben", thai), () => book("Ann", thai)],
     ["and a cancelled booking takes none.", "!booking.isCancelled", () => { cancelOn("2027-03-01"); return doorList(thai); }],
     ["A booking that is cancelled already,", "isCancelled) refuse"],
     ["More than 7 days before the start, all the money goes back, later half of it.", "const moneyBack",
       () => cancelOn("2027-03-12"), () => cancelOn("2027-03-13")],
   ];
   ```

3. Run `node <folder of this skill>/scripts/side-by-side.mjs sentences.ts src/office.ts`, with every file that has code of the request. It finds the lines, makes the calls, and prints a block:

   ```text
   The calls use:
     let today = new Date("2027-03-01")
     const { book, cancel, doorList } = openOffice(() => today)
     const thai = { title: "Thai", price: 1000, startsOn: new Date("2027-03-20") }
     const cancelOn = (day: string) => { const number = book("Cy", thai); today = new Date(day); return cancel(number); }

   `book` takes a place for a student and gives the number of the booking.
     :11  return bookings.length;
         book("Ben", thai)  →  1
         book("Ann", thai)  →  2

   and a cancelled booking takes none.
     :32  return bookings.filter((booking) => booking.course === course && !booking.isCancelled);
         cancelOn("2027-03-01"); doorList(thai)  →  Ann ↵ Ben

   A booking that is cancelled already,
     :18  if (booking.isCancelled) refuse("already-cancelled");

   More than 7 days before the start, all the money goes back, later half of it.
     :21  const moneyBack = daysToStart > 7 ? booking.course.price : booking.course.price / 2;
         cancelOn("2027-03-12")  →  950
         cancelOn("2027-03-13")  →  450

   No sentence names what these lines decide: :8, :15, :19, :22
   ```

   The last line is for the reader: it stays in the block, and needs no answer. Below the block the script asks about what is open, such as a limit that no call tries. Mend the code or `sentences.ts` and run it again, until each call gives what its sentence says.

4. Delete `sentences.ts`. End your reply, or the description of the pull request, with the whole block, copied as it was printed: the reviewer ticks it off. Above it, say what a helper does that the block shows only as `{ … }`. Below it stands this list:

   Not in the request:
   - A student can book the same course twice, and has two places then.

   It has at most five cases that the request leaves open, each with what the code does then, the one that costs most first.

Code that needs more than Node, such as a browser, gets the same block by hand: the line from the finished file (`cat -n`), and what you tried in the way the project runs it.

## To review code

Write `sentences.ts` for the code that you review, and report where a call gives something else than its sentence says, a sentence without code, and code without a sentence (the last line of the block names it). Without a request, write the sentences from the code: where you have to look elsewhere to write one, that name is a finding.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a question of the script that was wrong, a rule that did not fit real code), keep a list in the conversation and add one line as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script or the rule> · <stage>`

At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.
