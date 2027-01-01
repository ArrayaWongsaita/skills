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
- **Keep what happened, and work out the rest from it.** What a sentence says about each course is asked course by course: `bookingsOf(course).length * course.price`.
- **Names are the words of the request.** What a rule asks about is a value with its unit (`daysToStart`, `pricePerNight`), a yes or no reads as a statement (`isMember`), and a function is called after what it gives back (`initialsOf`). A number stands in its line, and gets a name when two places need it.
- **Shapes.** What a sentence names together stands in one line, such as a status and its reason: `failure(404, "seat-is-unknown")`. Two cases are a `? :`, more of them a function that returns early. Things of one kind are a table, a line for each: a command and its function, a field and what is right for it (`seats: (value) => isWholeNumber(value, 1, 8)`). A list goes through one chain, or through a `for` loop when each step needs the one before it or two lists come out. A `catch` stands around the one step whose failure the request speaks about.
- **A refusal leaves at once:** returned where the function gives an outcome or a `Response`, thrown where it gives a plain value, and then answered in one place, where the program meets its user.
- **The platform** has most machinery already: `Map.groupBy`, `toSorted`, `Response.json`, `parseArgs`, `?.`, `??`.
- **A comment** gives a reason that the code cannot show.

In old code, do this with the part that you change, and keep the names that other files use.

## When it works

Two scripts help here. Run them without opening them: they print all that they want to know, and code that is written for their questions reads worse than code that is written for a reader.

1. Run `node <folder of this skill>/scripts/readable.mjs` in the project. It looks at the lines that changed since the last commit, or at the files that you name, and asks about places that are often longer or harder than their request. Change each one, or leave it when the code is clearer as it is.

2. Put the request beside the code, which is also how you try it. Write `sentences.ts` beside `package.json`, or `sentences.tsx` for a component (see below): it is no test, and goes again in step 5. It has a row for each sentence about what the code has to do: the sentence as it stands in the request, a piece of the line that does it, or a list of pieces when several lines do, and calls that show it, made as a user of the code makes them. Every line has to be reached by some call, and a limit needs a call on each side. An order, a sum or a text that is put together needs one with things where each part of it matters. A step that changes something needs one that looks at it from outside. A sentence that the calls of another one show already needs none of its own.

   A call reads like its sentence. What the sentence counts is what a helper is given (`cancelDaysBefore(7)`), and it ends with what the sentence is about (`park(car).place`). It may be `async`. An error that is thrown is shown as it is.

   ```ts
   import { openOffice } from "./src/office.ts";

   const startsOn = new Date("2027-03-20");
   const [thai, yoga] = [{ title: "Thai", price: 1000, startsOn }, { title: "Yoga", price: 1000, startsOn }];
   const { book, cancel, doorList } = openOffice(() => new Date("2027-03-01"));
   const bookTimes = (times: number) => Array.from({ length: times }, () => book("Ben", thai)).at(-1);
   const cancelDaysBefore = (days: number, price = 1000) => {
     const { book, cancel } = openOffice(() => new Date(`2027-03-${20 - days}`));
     return cancel(book("Ben", { title: "Thai", price, startsOn }));
   };

   export default [
     ["`book` takes a place for a student and gives the number of the booking.", "return bookings.length"],
     ["A course has 12 places,", ">= 12", () => bookTimes(12), () => book("Cy", thai)],
     ["and a cancelled booking takes none.", "!booking.isCancelled", () => { cancel(1); return book("Cy", thai); }],
     ["`cancel` gives the money that goes back.", "return moneyBack - fee"],
     ["A booking that is cancelled already,", "isCancelled) refuse", () => cancel(1), () => cancel(99)],
     ["or whose course has started, is refused.", "daysToStart <= 0", () => cancelDaysBefore(1), () => cancelDaysBefore(0)],
     ["More than 7 days before the start, all the money goes back, later half of it.", "const moneyBack",
       () => cancelDaysBefore(8), () => cancelDaysBefore(7)],
     ["The school keeps a fee of 50 baht, but never more than the money that goes back.", "const fee", () => cancelDaysBefore(7, 60)],
     ["`doorList` names the students of a course in the order of the alphabet, one on each line.", ".toSorted()",
       () => { book("Ben", yoga); book("Ann", yoga); return doorList(yoga); }],
   ];
   ```

3. Run `node <folder of this skill>/scripts/side-by-side.mjs sentences.ts src/office.ts`, with every file that has code of the request. It finds the lines, makes the calls, watches the code while it runs, and prints a block:

   ```text
   The calls use:
     const startsOn = new Date("2027-03-20")
     const [thai, yoga] = [{ title: "Thai", price: 1000, startsOn }, { title: "Yoga", price: 1000, startsOn }]
     const { book, cancel, doorList } = openOffice(() => new Date("2027-03-01"))
     const bookTimes = (times: number) => Array.from({ length: times }, () => book("Ben", thai)).at(-1)
     const cancelDaysBefore = (days: number, price = 1000) => { … }

   `book` takes a place for a student and gives the number of the booking.
     :11  return bookings.length;
   A course has 12 places,
     :8  if (bookingsOf(course).length >= 12) refuse("course-is-full");
         bookTimes(12) → 12 · book("Cy", thai) → throws course-is-full

   and a cancelled booking takes none.
     :32  return bookings.filter((booking) => booking.course === course && !booking.isCancelled);
         cancel(1); book("Cy", thai) → 13

   `cancel` gives the money that goes back.
     :24  return moneyBack - fee;
   A booking that is cancelled already,
     :18  if (booking.isCancelled) refuse("already-cancelled");
         cancel(1) → throws already-cancelled · cancel(99) → throws booking-is-unknown

   or whose course has started, is refused.
     :19  if (daysToStart <= 0) refuse("course-has-started");
         cancelDaysBefore(1) → 450 · cancelDaysBefore(0) → throws course-has-started

   More than 7 days before the start, all the money goes back, later half of it.
     :21  const moneyBack = daysToStart > 7 ? booking.course.price : booking.course.price / 2;
         cancelDaysBefore(8) → 950 · cancelDaysBefore(7) → 450

   The school keeps a fee of 50 baht, but never more than the money that goes back.
     :22  const fee = Math.min(50, moneyBack);
         cancelDaysBefore(7, 60) → 0

   `doorList` names the students of a course in the order of the alphabet, one on each line.
     :28  return bookingsOf(course).map((booking) => booking.student).toSorted().join("\n");
         book("Ben", yoga); book("Ann", yoga); doorList(yoga) → Ann ↵ Ben

   No sentence names what these lines decide: :15
   ```

   The last line is for the reader: it stays in the block, and needs no answer. Below the block stand questions about what is open, for you alone, such as a line that no call gets to, a limit that no call stands at, or an order that the calls do not show. Mend the code or `sentences.ts` and run it again, until each call gives what its sentence says.

4. End your reply with the whole block, copied as it was printed: the reviewer ticks it off. Above it, say what a helper does that it shows only as `{ … }`. Below it stands this list:

   The request leaves open:
   - Can a student book the same course twice? Now they can, and have two places then.

   It has at most three questions to the person who wrote the request, each with what the code does now, the one that costs most first.

   For a pull request, write the description with this list at its end, and let the script put the block below it, with a box to tick for each sentence: `node <folder of this skill>/scripts/side-by-side.mjs --pull-request sentences.ts src/office.ts >> description.md`.

5. Delete `sentences.ts`.

### A component

In `sentences.tsx` each call gets an empty page, made with the jsdom or happy-dom of the project. It ends with the part of the page that its sentence is about:

```tsx
import { fireEvent, render } from "@testing-library/react";
import { PlantList } from "./src/plant-list.tsx";

const plants = [{ name: "Fern", daysDry: 7 }, { name: "Cactus", daysDry: 6 }];
const open = () => render(<PlantList plants={plants} />);

export default [
  ["A plant that had no water for 7 days is thirsty.", "daysDry >= 7 &&", () => open().getByRole("list")],
  ["`Only thirsty` hides the others.", "!onlyThirsty ||",
    () => { const page = open(); fireEvent.click(page.getByLabelText("Only thirsty")); return page.getByRole("list"); }],
];
```

The block shows what a person reads there. `[Water]` is a button, `Search "fe"` a field with its text, and `[x] Only thirsty` a box that is ticked:

```text
A plant that had no water for 7 days is thirsty.
  :19  {plant.daysDry >= 7 && <b>thirsty</b>}
      open().getByRole("list") → - Fern thirsty [Water] ↵ - Cactus [Water]
```

Code that needs more than Node and such a page gets the same block by hand: the line from the finished file (`cat -n`), and what you tried in the way the project runs it.

## To review code

Write `sentences.ts` for the code that you review, and report where a call gives something else than its sentence says, a sentence without code, and code without a sentence (the last line of the block names it). Without a request, write the sentences from the code: where you have to look elsewhere to write one, that name is a finding.

## Reporting problems with this skill

When something in this skill goes wrong or does not fit (a script error, a question of the script that was wrong, a rule that did not fit real code), keep a list in the conversation and add one line as soon as you see it:

`- <bug|improvement|docs> · <what happened> · <where: the script or the rule> · <stage>`

At the end of the run, if any line has no ` → ` mark yet, offer once to report them with the `report-skill-issue` skill, or at once if a problem stops the run. Then mark each line the offer covered: ` → <issue URL>` once reported, or ` → not reported (<date>)` if the user declined or dropped it. A marked line is never offered again. If `report-skill-issue` is not installed, list the unmarked lines in your final report instead.
