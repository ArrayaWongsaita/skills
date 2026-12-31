# Design: readable-code, from the beginning

Status: proposed. The owner asked for experiments without questions, until they say that it is enough. Nobody but models has judged the result yet: see Limits.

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
- **The request and the code side by side** at the end of the reply: each sentence of the request, the line that does it, and what came out when it was called. A second script prints this block. It looks the lines up and makes the calls itself, so nothing in it is told from memory, and it begins with the values that the calls use, so that a reader can check an outcome. What it can settle it settles without a question, and it asks about little more than a limit that was tried on one side. Below the block stands what the request leaves open.

The block goes in both directions: each sentence has its code, and its last line names the lines of the code that decide something which no sentence names. The reviewer has most of the review without opening a file. It is the part that nothing else gives: one sentence about style brings a good part of the gain in size, see Results.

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

## How it was measured

Twelve tasks with hidden tests: rules, a flow with retries, an HTTP API, a React component, a report, a command line tool, a feature in an existing project, old code to clean up, a request in Thai, and a shop with seven functions and about 30 sentences. In 20 rounds DeepSeek V4.1 Flash wrote about 430 programs, most of them with one of the 45 versions of the skill, and Claude Opus wrote 17. Each task was also written without anything, with one sentence ("Write code that is short, easy to read, and says what it means."), and by the author of the skill as well as they could, which shows how much room is left.

**The main measure** is what a reviewer has to read. A worker that knew nothing about the versions said for each sentence of the request which lines a reviewer needs to be sure. For the unseen tasks this was done twice, with other programs of the skill and in another order. The two counts differ in their level (one finds about a sixth fewer lines everywhere), and agree on the distance between the ways.

**Unseen tasks.** After 17 rounds it turned out that six examples in the text had come from the twelve tasks. The text takes its examples from other subjects since then, and three new tasks (a water bill, a shopping list, a service for short links) were written, which no version had seen. Their numbers count.

## Results

The three unseen tasks, DeepSeek V4.1 Flash: two runs of each task without the skill, and 27 programs with its last five versions, which differ only in the block:

| | nothing said | one sentence | the skill | by the author |
|---|---|---|---|---|
| programs that pass all hidden tests | 6 of 6 | 6 of 6 | 26 of 27 | 3 of 3 |
| lines of code | 88 | 68 | 58 | 37 |
| lines a reviewer reads for a sentence | 3.9 | 3.3 | 2.8 | 2.3 |
| lines that belong to no sentence | 23 | 21 | 16 | 7 |
| tokens the worker writes, thoughts included | 5,000 | 5,000 | 21,900 | |
| seconds | 41 | 44 | 151 | |

The twelve older tasks, with an earlier version (v38). The shop, the largest one, was written several times:

| | nothing said | one sentence | the skill | by the author |
|---|---|---|---|---|
| runs that pass all hidden tests | 20 of 21 | 11 of 12 | 14 of 14 | 12 of 12 |
| lines of code | 123 | 106 | 88 | 67 |
| lines a reviewer reads for a sentence (eight tasks) | 5.1 | 4.3 | 4.2 | 3.5 |
| tokens the worker writes, thoughts included | 7,200 | 8,200 | 24,600 | |

Claude Opus, three of the older tasks (a library, a report, an HTTP API), with v35:

| | nothing said | one sentence | the skill |
|---|---|---|---|
| runs that pass all hidden tests | 3 of 3 | 3 of 3 | 3 of 3 |
| lines of code | 271 | 181 | 155 |
| tokens, with all that it read | 146,000 | 137,000 | 201,000 |
| seconds | 637 | 554 | 852 |

- **The code is shorter, and a reviewer reads less for each sentence:** 28 % less than without anything, and 13 % less than with one sentence. Both counts say so.
- **It is as right, not more right.** Without anything it was right nearly as often.
- **What only the skill gives is the block,** and the list of what the request leaves open below it. That list found gaps that no test looks for, such as a reservation that nobody clears when the book is lent.
- **It costs about four times the tokens for DeepSeek, and a third more for Claude.** Finding calls that try each limit is most of it. A change of one sentence costs 3,000 to 5,000 tokens.
- **The block can be green while the code is wrong.** In one service for short links the name of an ended link was free again, but a visit still found the old link. The block tried only the answer to the new link, and nobody visited it. The hidden tests had missed it too. Since then the example looks at a step from outside, but only three of ten workers copied that for this sentence. All four reviews of the program by a fresh worker found the fault, with and without the skill. So the block saves a reviewer work, and does not take the place of one.

## What showed nothing

- **Ranking by a model.** Two runs with another order disagreed about everything but the extremes.
- **Small local models** (`qwen3.5:4b`, `ministral-3:3b`) as readers of the results: they could not tell the versions apart, and not even a faulty program from a right one.
- **Planted faults for a strong reader.** DeepSeek found 12 of 12 by reading, with and without the skill. For a machine the style makes no difference at this size.

## Limits

- One run for most tasks and versions, and three for Claude in all, so a difference between two versions of the skill can be chance: two runs of the same task with the same version differ by up to half in lines and by twice in tokens. The difference to no skill is larger than that.
- It costs work: see the tokens and seconds above. Most of it goes into finding calls that try each limit, which is what a tester does. The price is paid once, and saves the reviewer the same work.
- In larger programs the skill brings less: the author's own versions are up to half shorter still.
- The sentences, the tasks and the hidden tests were written by the author of the skill.
- A page with a reading test for the owner exists. Its result, when there is one, counts more than all of the above.
