# Design: readable-code, from the beginning

Status: proposed. The owner asked for experiments without questions until they say that it is enough, which they did after round 30. Nobody but models has judged the result yet: see Limits.

## Intent and why

The owner wants code that is short, easy to read and says what it means, because they read what agents write before it is merged. The old skill covered only `domain/` and `application/` of the `arch-*` family. This one is for TypeScript and JavaScript in any project, and it was not to build on the old one: there may be a better way that nobody has asked for.

## Goals

1. A reviewer needs few lines to be sure that a sentence of the request is fulfilled.
2. The code is shorter than without the skill, and just as right.
3. It works for a mid-size model and for Claude, for new code, in an existing project, and in a review.

## Non-goals and anti-goals

- A linter, or a rule that stops a build. The script asks questions, and the writer decides.
- The shortest code. The blind judge put the densest programs last.
- New rules for the `arch-*` family. Its contract and its checks stay as they are, and its page moved to `references/architecture.md`.

## The idea

Code is the request said again: the same words, in the same order, one line for each sentence and one sentence in each line. Three things bring a writer there:

- **An example**: a small whole program with its request above it. Writers copy it, and forget what only a list says.
- **A script** that asks about places which are often longer or harder than their request. Without it no worker came back to its code.
- **The request and the code side by side** at the end of the reply: each sentence of the request, the line that does it, and what came out when it was called. A second script prints this block. It looks the lines up and makes the calls itself, for a component on a page that it makes with the jsdom or happy-dom of the project, so nothing in it is told from memory, and it begins with the values that the calls use, so that a reader can check an outcome. Below the block stand at most three questions that the request leaves open, each with what the code does now. For a pull request the script writes it into the description itself, as a list with a box for each sentence: GitHub keeps what the reviewer has ticked off.

The block goes in both directions: each sentence has its code, and its last line names the lines of the code that decide something which no sentence names. The reviewer has most of the review without opening a file. It is the part that nothing else gives: one sentence about style brings a good part of the gain in size, see Results.

**The calls have to prove their sentence.** A call that gives the right thing can look just the same when the line does nothing: "the most points first" was shown with teams that stood in that order by goal difference too. So the code runs with a watcher at each limit, order, filter, rounding and function, and the script asks the writer about three things: a limit that no call stands at, an order (each of its rules), a filter or a rounding that changed nothing, and a place that no call gets to. What it can settle it settles without a question. Near to this are mutation testing and the search for [pseudo-tested code](https://arxiv.org/pdf/1807.05030); no source was found that ties a sentence, its line and its outcome together like that.

What is close to it: a traceability matrix in regulated trades, [FitNesse](https://fitnesse.org/) and [Concordion](https://concordion.org/), which run the examples of a specification but do not show the line of code, and [TraceCoder](https://arxiv.org/pdf/2607.26307), which ties generated lines to the test that led to them.

## Approaches

Twelve ways to write the same eight programs were compared with small local readers that had to find planted faults and to predict outcomes: comments everywhere, each condition a function (the old skill), a line for each sentence, rules as sentences, everything in tables, `must(what is true, reason)`, as short as possible, constants for all numbers, the rules as comments on top, and others. No way was better than a line for each sentence with both readers, and only "as short as possible" was shorter; both readers understood that one worse.

| Approach | What it gives up | |
|---|---|---|
| Neither list nor example, only the sentence about style, the script and the table | With DeepSeek three larger programs had 123 lines on average, no fewer than with the sentence alone (111) | not chosen |
| The example without the list | 102 lines for the same three programs, 94 with the list | a short list |
| Named conditions and constants, as in the `arch-*` core | Two to three times as many lines, and no fault was found more often | not chosen for general code |
| A linter with fixed limits | Good code breaks each such limit somewhere | a script that asks |
| A table by hand with line numbers | One writer named the right line for a sentence that this line does not fulfil | the code itself |
| A table by hand with the code | Two of eight large programs gave no price back where the request says "gives the price", and their tables did not show it | the calls, and what they gave |
| A table by hand with the calls and what they gave | Five of 25 large programs gave no price back, and the tables of all five had a price as the outcome | a script that makes the calls |
| The script prints a table | In a terminal it has a quarter to a half more lines than the same content as a list, and two writers shortened it by hand | not chosen |
| The script prints a list, from a file `proof.ts` | Half of the writers left it out, because a proof sounded like a test and the task wanted none. The others told the list again in their own words | a block of text, from `sentences.ts` |
| Every sentence and its line written down before the first file, or `sentences.ts` as the try-out of the code | Workers go through the sentences in their thoughts anyway: the same size, the same faults, and up to twice the cost | after the code |
| Two calls for every sentence | A third more tokens, and not one test more that passes. A line such as `if (booking.isCancelled) refuse("already-cancelled")` says it all | calls where code is easily wrong |
| The script asks about each decision that no sentence names | It made code worse: `?? refuse("wrong-moment")` became `!`, and `Math.floor` got a wrapper, so that the question was gone | the last line of the block tells the reader |
| The script asks for a helper when the way to a call is long | Writers hid what they called: `reusedName()  →  201` | the script prints each step, `…` for those that the call above has too, and what the helpers do |
| The script asks about a list that is searched by the same key in two ways, as in the one program with a fault that its block did not show | 8 of 433 programs do that, and 7 of them are right | not built |
| The script leaves a line without its effect and makes all calls again, to see whether anybody notices | A second program, 1 to 11 seconds, and 17 places found where watching finds 75 | the code is watched while the calls run |
| The text says which sentences need a call | It did nothing, or writers left out 5 of 15 sentences, the hardest among them, because "the line says it all" | the script asks about what no call gets to |
| The script leaves out the calls that run nothing new | The block was a quarter shorter, and about 26 of 125 sentences had lost a part of their proof | all calls stand below their sentence, equal outcomes once |
| Paragraphs: several sentences with their lines, and then their calls | A reader no longer sees which call belongs to which sentence | not chosen |
| A step that says to write the code a second time once it works | It became a review, or was skipped | not chosen |
| The block of a component by hand | It had the lines and no outcome: the worker had tried the component with a test and deleted it | the script makes a page, and shows what a person reads on it |
| A list of up to five cases that are "not in the request" below the block | 26 of 33 lists had exactly five, and about half of the points were padding, often said by the request itself | at most three questions to the person who wrote it, each with what the code does now |
| The script gives a line another value and makes all calls again: does what came out below its sentence depend on it at all? | 1 of 100 sentences had calls that show nothing of their line, and half of these questions were wrong ("a text that cannot be sent stops nothing") | not built |

## How it was measured

Twelve tasks with hidden tests: rules, a flow with retries, an HTTP API, a React component, a report, a command line tool, a feature in an existing project, old code to clean up, a request in Thai, and a shop with seven functions and about 30 sentences. In 30 rounds DeepSeek V4.1 Flash wrote about 540 programs, most of them with one of some 55 versions of the skill, and Claude Opus wrote 17. Each task was also written without anything, with one sentence ("Write code that is short, easy to read, and says what it means."), and by the author of the skill as well as they could, which shows how much room is left.

**The main measure** is what a reviewer has to read. A worker that knew nothing about the versions said for each sentence of the request which lines a reviewer needs to be sure. For the unseen tasks this was done twice, with other programs of the skill and in another order. The two counts differ in their level (one finds about a sixth fewer lines everywhere), and agree on the distance between the ways.

**Names.** A reader has to learn each name that the request does not have. A script counts those that a program declares, without a judge.

**Unseen tasks.** After 17 rounds it turned out that six examples in the text had come from the twelve tasks. The text takes its examples from other subjects since then, and six new tasks were written, which no version had seen: a water bill, a shopping list, a service for short links, a league table, an import of contacts, a station for bikes. Their numbers count. Later versions ran on them again, so they are no longer unseen for a version after this one.

## Results

The six unseen tasks, DeepSeek V4.1 Flash: two runs of each task without the skill, and 69 programs with its last ten versions, which differ mostly in the block. Each task counts the same:

| | nothing said | one sentence | the skill | by the author |
|---|---|---|---|---|
| programs that pass all hidden tests | 12 of 12 | 11 of 12 | 67 of 69 | 6 of 6 |
| lines of code | 97 | 78 | 66 | 44 |
| lines a reviewer reads for a sentence (versions 40 to 45) | 4.5 | 3.9 | 3.3 | 2.6 |
| names that the request does not have | 13.7 | 12.3 | 7.7 | 4.0 |
| tokens the worker writes, thoughts included | 5,700 | 5,800 | 25,300 | |
| seconds | 47 | 46 | 162 | |

The twelve older tasks, with an earlier version (v38). The shop, the largest one, was written several times:

| | nothing said | one sentence | the skill | by the author |
|---|---|---|---|---|
| runs that pass all hidden tests | 20 of 21 | 11 of 12 | 14 of 14 | 12 of 12 |
| lines of code | 123 | 106 | 88 | 67 |
| lines a reviewer reads for a sentence (eight tasks) | 5.1 | 4.3 | 4.2 | 3.5 |
| tokens the worker writes, thoughts included | 7,200 | 8,200 | 24,600 | |

The last versions (v55 and v57) wrote each of the twelve once more: all pass, with 84 lines and 26,600 tokens on average.

Two components of React, a list of courses and a form with invitations, with the last version (v58):

| | nothing said | the skill, twice each | by the author |
|---|---|---|---|
| runs that pass all hidden tests | 2 of 2 | 4 of 4 | 2 of 2 |
| lines: the list, the form | 117, 124 | 83 and 93, 93 and 108 | 84, 82 |
| tokens the worker writes, thoughts included | 2,000, 5,700 | 17,600 to 37,800 | |

All four blocks came from the script, with what a person reads on the page. In the round before, without a page, the worker wrote the block by hand, and no line of it had an outcome.

Claude Opus, three of the older tasks (a library, a report, an HTTP API), with v35:

| | nothing said | one sentence | the skill |
|---|---|---|---|
| runs that pass all hidden tests | 3 of 3 | 3 of 3 | 3 of 3 |
| lines of code | 271 | 181 | 155 |
| tokens, with all that it read | 146,000 | 137,000 | 201,000 |
| seconds | 637 | 554 | 852 |

- **The code is shorter, and a reviewer reads less for each sentence:** a quarter less than without anything, and 15 % less than with one sentence.
- **Its names come from the request.** One sentence about style makes code shorter, and does nearly nothing for the names.
- **It is as right, not more right.** Without anything it was right just as often.
- **What only the skill gives is the block,** and the list of what the request leaves open below it. That list found gaps that no test looks for, such as a reservation that nobody clears when the book is lent.
- **It costs four to five times the tokens for DeepSeek, and a third more for Claude.** Finding calls that try each limit is most of it. A change of one sentence costs 3,000 to 5,000 tokens.
- **The block is one and a half times as long as the code:** 100 lines against 67. A reviewer who reads all of it reads more, and has to look nothing up: each line stands below the sentence that it fulfils, with what came out.
- **Workers copy it as it is:** 24 of the last 26 replies held it exactly as the script had printed it, and seven of seven descriptions of pull requests got it from the script itself.
- **The block can be green while the code is wrong.** In two of 20 services for short links the name of an ended link was free again, but a visit still found the old link. The block tried only the answer to the new link, and nobody visited it. The hidden tests had missed it too. All four reviews of the first of them by a fresh worker found the fault, with and without the skill. One of 13 league tables sorted the goal difference the wrong way round, and in the data of its calls nothing depended on it: since then the code is watched. So the block saves a reviewer work, and does not take the place of one.

## What showed nothing

- **Ranking by a model.** Two runs with another order disagreed about everything but the extremes.
- **Small local models** (`qwen3.5:4b`, `ministral-3:3b`) as readers of the results: they could not tell the versions apart, and not even a faulty program from a right one.
- **Planted faults for a strong reader.** DeepSeek found 12 of 12 by reading, with and without the skill. For a machine the style makes no difference at this size.

## Limits

- One run for most tasks and versions, and three for Claude in all, so a difference between two versions of the skill can be chance: two runs of the same task with the same version differ by up to half in lines and by twice in tokens. The difference to no skill is larger than that.
- It costs work: see the tokens and seconds above. Most of it goes into finding calls that try each limit, which is what a tester does. The price is paid once, and saves the reviewer the same work.
- In larger programs the skill brings less: the author's own versions are up to half shorter still.
- The page for a component has no stylesheet, so the block also shows what only a class hides. Nothing on it is measured: no size, no place, no color.
- After the last run the script still got small changes (how a select, a link around a whole card, a broken-up tag and the spaces of a text are shown, and how packages are imported). They have tests, and no worker has used them yet.
- The sentences, the tasks and the hidden tests were written by the author of the skill.
- A page with a reading test for the owner exists. Its result, when there is one, counts more than all of the above.
