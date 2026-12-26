# Design: `arch-nextjs`, a web app whose components are used again

- Date: 2026-12-26
- Status: Approved on 2026-12-26. The owner asked for the research, the trials and the design, and left the "how" to the agent.
- Adds to `2026-12-26-architecture-contract-2-design.md`: contract 2.1 with a place for the components of a web app. No rule of 2.0 changes.

## Intent

The architecture family has a skill for the server (`arch-nestjs`) and none for the web. The owner wants one for Next.js, and what matters most to them is that components are well made and used again. An agent writes a new component faster than it finds the old one, so a project fills up with near-copies, and the reviewer reads the same table three times.

The skill has to lead to a web app in which

1. a component that is there gets used, and one that is missing is made once, in the place where the next one looks for it,
2. a reviewer sees from `page.tsx` what a page consists of, and finds each part by its file name,
3. a form is short, checks what was typed in the browser and on the server with one schema, and says every refusal at its field,
4. the title of a page is there at once, whatever the data does. Where the title is itself loaded, such as the name of a customer, a skeleton is.

**Not goals:** a registry of components for several projects (the owner chose the set that comes with the skill), a visual design, a sign-in library, translations, and teaching Next.js: its documentation lies in `node_modules/next/dist/docs/`.

**It has failed when** agents follow it and the reviewer still has to look for copies by hand, or when it is so strict that a small page needs more files than it has parts.

## What others found

| Finding | Source | What follows |
|---|---|---|
| Changes by agents repeat existing code 1.87 times as much as those by people, and reviewers rate them no worse | [arXiv 2601.21276](https://arxiv.org/abs/2601.21276) | reuse needs a check, not only advice: the reviewer does not notice |
| A skill alone was not opened in 56% of the cases and helped as little as none (53%). Named in `AGENTS.md`: 79%. An index in `AGENTS.md`: 100% | [Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals) | `AGENTS.md` names the skill and the command that lists the components |
| Context files raise the cost by more than 20% without more success, but what they ask for is done | [arXiv 2602.11988](https://arxiv.org/abs/2602.11988) | few lines, and only what the code does not show |
| Files that stand first in a review get more comments | [arXiv 2208.04259](https://arxiv.org/abs/2208.04259) | the report says what to read first |
| `<form action>` empties the fields after every action, also after a refusal | [React](https://react.dev/reference/react-dom/components/form) | a form with fields does not use it |
| Actions run one after another, and anybody can call them with any value | [Next.js](https://nextjs.org/docs/app/guides/server-actions), [its guide on security](https://nextjs.org/docs/app/guides/data-security) | the frame of an action checks person and values, not the author |
| Pages that were left stay in the document, hidden | [React](https://react.dev/reference/react/Activity), and seen in the trials | no fixed `id`, and tests look for what is visible |
| shadcn's own page for React Hook Form needs about 25 lines for each field | [shadcn/ui](https://ui.shadcn.com/docs/forms/react-hook-form) | one component for each kind of field |

Also read:

- on folders: [Bulletproof React](https://github.com/alan2207/bulletproof-react/blob/master/docs/project-structure.md), whose features do not import each other either, and [Feature-Sliced Design](https://feature-sliced.design/docs/reference/layers), which has more layers than a small project needs
- on components: the [composition patterns](https://github.com/vercel-labs/agent-skills/tree/main/skills/composition-patterns) of Vercel, [The Wrong Abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction) and [AHA Programming](https://kentcdodds.com/blog/aha-programming) on when a copy is better
- on pages: [async-react-demo](https://github.com/nextjs/async-react-demo) and the [guide on interactive apps](https://nextjs.org/docs/app/guides/interactive-apps) of Next.js
- on forms and actions: [Conform](https://conform.guide/integration/nextjs), [TanStack Form](https://tanstack.com/form/latest/docs/comparison), [next-safe-action](https://next-safe-action.dev/docs/define-actions/validation-errors)

## Approaches

| | A. `src/features/<subject>/` (chosen) | B. UI inside `src/modules/<module>/presentation/nextjs/` | C. A React skill for components and forms, and a thin `arch-nextjs` |
|---|---|---|---|
| Idea | the UI of a subject in one folder, beside the business code | everything about a subject under its module | two skills, one for each concern |
| For it | fits a project without modules, in front of an API, just as well. A page may show two modules | one folder to open for a subject | a second React framework could use the first skill |
| Against it | a subject has two folders, `modules/loans/` and `features/loans/` | queries and actions need the host, which a module may not import, so a subject spreads over three places. In front of an API there are no modules | two skills to read for every page, before there is a second framework |

A it is. Components and forms get sections of their own in the skill, so C stays a cheap step later.

## The structure

```
src/
  app/                          pages: the address, the title, and which parts stand there
    loans/page.tsx
  features/<subject>/           parts that use the words of the business
    borrow-form.tsx
    my-loans.tsx                loads, and says what happens without data
    loan-status.tsx             shows
    loans.queries.ts            what the feature reads
    loans.actions.ts            what it changes
    loans.schema.ts             what may be typed into its forms
    loans.labels.ts             words for values that the business only has names for
  shared/
    blocks/                     parts for every page: PageHeader, EmptyState, ConfirmDialog, FormDialog
    form/                       the form: useActionForm, Form, the fields, SubmitButton, the frame of an action
    ui/                         made by shadcn, never edited by hand
  hosts/nextjs-<system>.host.ts the only door to the business
  modules/                      the business, as in every project of the family
test/browser/<subject>.browser.ts
```

**One question gives the place:** does the component still mean something without the words of the business? Yes: `shared/`. No: `features/<subject>/`. Only this one page needs it: beside `page.tsx`.

**Imports go one way:** `app` > `features` > `shared/blocks` > `shared/form` > `shared/ui`. A feature never imports another one. When a page shows both, it puts them together with `children`:

```tsx
<EquipmentDetails equipmentId={equipmentId}>
  <BorrowSection equipmentId={equipmentId} />
</EquipmentDetails>
```

`children` load after the part around them, which is right for what makes no sense without it. What can stand alone goes beside it, and both load at the same time.

**A component moves up at its second real use,** when both places change for the same reason. Two that only look alike stay apart: a wrong abstraction costs more than a copy.

**It can be found.** Every component in `shared/` has one line above it that says when to use it. `pnpm parts` prints all of them from the code, with what they take, so the list is never old. `AGENTS.md` names the command.

**How a component is made**, in the skill as rules with one example each: `children` instead of switches, `variant` for another look and another component for another structure, one value for a status, no margin of its own, and in `shared/` no module, host, query or action.

## A page

```tsx
export default function MyLoansPage() {
  return (
    <>
      <PageHeader title="My loans" />
      <Suspense fallback={<TableSkeleton />}>
        <MyLoans />
      </Suspense>
    </>
  );
}
```

It is not `async`, so the title does not wait. Every part that waits has a `<Suspense>` of its own, so two of them load at the same time. A section loads, a card shows: only the second kind is worth using again. `"use client"` stands only where somebody clicks or types.

## A form

React Hook Form and Zod, as the owner proposed, behind one hook, so that no feature writes the same thirty lines again:

```tsx
export function BorrowForm({ equipmentId }: { equipmentId: string }) {
  const form = useActionForm(borrowSchema, { startValues: { equipmentId, from: "", until: "", purpose: "" }, action: borrowEquipment });
  return (
    <Form form={form}>
      <TextField form={form} name="from" label="From" type="date" />
      <TextField form={form} name="until" label="Until" type="date" />
      <TextField form={form} name="purpose" label="Purpose" />
      <SubmitButton form={form}>Borrow</SubmitButton>
    </Form>
  );
}
```

```ts
export const borrowEquipment = signedInAction(borrowSchema, async (asked, borrowerId) => {
  const borrowed = await loansModule().borrowEquipment({ ...asked, borrowerId });
  if (isRejected(borrowed)) return refusedWith(BORROW_REFUSALS[borrowed.reason]);
  redirect("/loans");
});
```

- **Three places check, each for its own reason:** the schema in the browser, so that nobody waits; the same schema in the action, because anybody can call it; the module, because only it knows the rules.
- **`signedInAction` asks who is there and checks every value** before a line of the feature runs. It cannot be forgotten, because `pnpm check` accepts no other kind of action, except `openAction` for what everybody may do. The type of the action comes from the schema, so a form that leaves out a field does not compile.
- **`BORROW_REFUSALS`** has the words for every reason that the module can refuse with, and the field where they stand. A new reason in the module does not compile until it has words. A refusal of one row stands at that row: `field: "parts.*.count"`, and the action says which one.
- **What is typed is text.** The schema makes a number or a price of it, so the action passes on what it gets.
- **The name of a field is checked by the compiler,** because every field gets `form={form}`. A context would be shorter and would find a typing mistake only in the browser.
- **A form in a dialog** needs no code: `FormDialog` closes when the form inside has saved, and it can stand in a server component.

Considered: Conform (made for forms that work without JavaScript, and it needs the uncontrolled `<form action>`), TanStack Form (no gain over React Hook Form for these forms, and the owner knows the other one), `next-safe-action` (checks the values, has middleware for who is signed in and hooks for forms; but it is one more package with a result of its own between the feature and the module, for what `action.ts` does in 25 lines). `zod/mini` saves 14 kB on a page and reads worse.

## Where the business is

The features ask `loansModule()` of the host and do not know what stands behind it:

| The business | The host opens | Tried |
|---|---|---|
| in this program | the modules | the trial projects |
| in another program of the same project, such as a NestJS server | `doorOverHttp<LoansModule>()(loansRoutes, …)`: the route table of the contract gives a client with the same types, in 38 lines | 22 of 22 browser tests. With a server that `arch-nestjs` made, in the same project: 14 of 14 hidden tests of the repair shop |
| an API of somebody else | `loansApi(apiAt(…))`: `src/api/loans.api.ts` has one line for each request, with the shape of the answer in Zod and the refusals that a person can do something about, on 54 shared lines | 22 of 22 browser tests |

A worker built the whole repair shop on the third one, see below. Between the first two only the host changes. In the third one the API knows who asks from the token, so the actions do not pass the person on.

**Who may look** is asked in every query and never in a layout. An app with a page to sign in sends everybody else there from the host, with one function, `signedInOrSent()`. Then no query gives `null` and no section says "sign in first". This was tried: without a sign-in the browser ends at the page for it, and no data is in the answer.

## What comes with the skill

| Part | Files | What it settles once |
|---|---|---|
| `src/shared/form/` | `useActionForm`, `Form`, `TextField`, `TextAreaField`, `SelectField`, `CheckboxField`, `SubmitButton`, `useField` and `FormField` for a new kind of field, the frame of an action, `typed.ts` for what is typed as a number or a price, and `language.ts` | what was typed stays after a refusal, the first wrong field gets the focus, two clicks send once, the form is empty after saving, a broken connection says so |
| `src/shared/blocks/` | `PageFrame`, `MainNav`, `PageHeader`, `BackLink`, `Section`, `Facts`, `EmptyState`, `Notice`, `TableSkeleton`, `Day`, `Money`, `ChoiceLinks`, `ActionButton`, `ConfirmDialog`, `FormDialog` | the frame of every page, buttons that say what the action refused, and dialogs that close when their page is left |
| `src/shared/ui/` | nothing: `pnpm exec shadcn add …` makes them in the project | |
| `src/shared/nextjs-responses.ts` | `doorOverHttp`, `apiAt` | the business in another program |
| `scripts/` | `parts.mjs`, `check-parts.mjs` | the list, and the check |
| `test/browser/` | `person.ts`, and `playwright.config.ts` beside `package.json` | tests see only what a person sees |
| settings | `next.config.ts`, `tsconfig.nextjs.json`, `components.json`, `postcss.config.mjs`, `globals.css`, `architecture/stacks/nextjs.json`, `nextjs.eslint.mjs` | Cache Components, Partial Prefetching, React Compiler, typed routes |

The first design left `Money` and `Day` to each project. Then all six workers who had built the repair shop had written them again, and none of the six prices had a separator for thousands. So they are in the template, in the language that `language.ts` says.

## Contract 2.1

An addition, so MINOR. A stack still connects without an edit of a file that is there, and the core does not learn a word about React. `architecture/stacks/<stack>.json` gets four optional fields:

| Field | Meaning | In `nextjs.json` |
|---|---|---|
| `order` | folders, each of which imports only from itself and from those after it | `src/app`, `src/features`, `src/shared/blocks`, `src/shared/form`, `src/shared/ui` |
| `apart` | folders whose own folders do not know each other | `src/features` |
| `lint` | a file with ESLint settings for the files of the stack | the rules of React and of its compiler, and no promise that nobody waits for, in `.tsx` |
| `checks` | commands that `pnpm check` runs first | `next typegen`, `node scripts/check-parts.mjs` |

Besides, `tsconfig.json` gets the short name `#features/*`, and `pnpm check` a first step, `pnpm run stacks`. A file `src/app/web.d.ts` brings the types of the browser, so that `tsconfig.json` does not need them.

What changes in the text of the contract:

- "Layout" gets a line for the own folders of a stack.
- "Stacks" gets the four fields. Its sentence "its own folders only connect" becomes "its own folders show or connect"; what they may import stays as it is. To what `pnpm add` writes comes what `pnpm pkg set` writes: the scripts `dev`, `build`, `start`, `parts` and `browser`.

The own folders of Next.js are those of `order`, and `src/api` with the kind `api` for an API of somebody else.

This was tried in a copy of the core: 25 changed lines in four files (`.dependency-cruiser.cjs`, `eslint.config.mjs`, `scripts/architecture.cjs`, `tsconfig.json`), two in the scripts of `package.json`, and a new `scripts/check-stacks.mjs` of 13 lines. The whole `pnpm check` passes in 6 seconds. 19 faults were planted, one at a time and at least one for each line of the next table, and all of them were found.

## What `pnpm check` finds

| Finds | By |
|---|---|
| a feature that imports another one, a shared part that knows a feature, a host or a module, a `ui` part that knows a block | `order`, `apart` |
| `<button>`, `<input>`, `<table>`, `<h1>`, `<form>` and others written by hand although there is a part for them; `useForm` instead of `useActionForm`; a dialog put together outside `shared/blocks/` | `check-parts.mjs` |
| an action that is not made by `signedInAction` or `openAction`, and a query that neither asks who is signed in nor says why everybody may see this | `check-parts.mjs` |
| two components that are the same in 70% of their text or more | `check-parts.mjs` |
| a shared part that does not say when to use it, a component of a feature that nobody uses | `check-parts.mjs` |
| a hook in the wrong place, a value read from a ref while drawing, a promise that nobody waits for | ESLint |

A project that has old pages runs `check-parts.mjs --since main`: it names only what stands in files that were changed since then.

What no tool sees, and the reviewer has to: whether a component stands in the right place, whether its name says what it shows, and two components that do the same in other words.

## How it was tried

In throwaway projects outside this repo. The workers were `vibe` with DeepSeek V4.1 Flash, 14 runs, each in a fresh copy and without a word about what was measured. What they built was judged by browser tests that they never saw, and by counting in the code.

### Does guidance change what gets used again?

One task, a second feature with two forms, a dialog and a list, in an app that has 12 shared parts for it:

| | nothing said | a few lines in `AGENTS.md` |
|---|---|---|
| **The first feature is a good example** | 2 runs | 5 runs, with three kinds of lines |
| shared parts used, of 12 | 12, 12 | 11 to 12 |
| made by hand although it is there | 0, 0 | 0 in all |
| runs in which a feature imports another one | 2 of 2 | 0 of 5 |
| runs that built a second frame for a dialog | 2 of 2 | 5 of 5 |
| **The first feature is old code, made by hand** | 2 runs | 2 runs |
| shared parts used, of 12 | 12, 12 | 12, 12 |
| made by hand although it is there | 1, 1 | 0, 0 |
| runs in which a feature imports another one | 2 of 2 | 0 of 2 |
| million tokens | 20.4, 8.5 | 10.0, 9.9 |

- **What is there, under an obvious name, gets used,** even when nobody says so. So the parts are the first half of the skill, and the text the second.
- **What is missing does not get made for the next one.** Nobody moved the frame of the dialog to `shared/`. So the template brings `FormDialog`, and the check refuses a dialog that is put together in a feature.
- **Guidance keeps the features apart,** in 7 of 7 runs, against 0 of 4 without it. It does not make a run cheaper: the first pair beside old code looked like half the tokens, and the second one did not.
- A list of all components written into `AGENTS.md` did no better than the command that prints it, so the skill has the command only.

### Does the skill carry a worker through a whole app?

A repair shop with six pages: numbers, a search, a filter, a form in a page and one in a dialog, rows that come and go, a button for each step, a question before the last one. The business was there, no page was.

| | First draft | Mended draft | In front of an API |
|---|---|---|---|
| hidden browser tests, of 14 | 14 | 14 | 14 |
| `pnpm check` and `next build` | pass | pass | pass |
| elements by hand, imports between features, dialogs outside `blocks/` | 0 | 0 | 0 |
| files of the template that the worker had to mend | 3 | 0 | 0 |
| files of features, and their lines | 25, 649 | 25, 677 | 26, 658 |
| longest file, longest `page.tsx` | 50, 28 lines | 75, 25 lines | 52, 35 lines |
| files with `"use client"` | 4 | 4 | 5 |
| minutes, million tokens (nearly all from the cache) | 14, 17 | 15, 20 | 18, 30 |

Three workers that knew nothing of each other gave 15 of their 25 or 26 files the same names. Most of the others are the same parts under another name, such as `stage-links.tsx` and `stage-filters.tsx`. The words of one hidden test were widened: it did not accept "No such customer" for a customer who is not there.

At the end the app of the second run was put into a project that the commands of the skill had made from an empty folder, with contract 2.1: `pnpm check` and all 14 tests pass there too.

### What the trials changed

| Seen | Changed |
|---|---|
| My own form hook did not empty the form after saving: React Hook Form 7.94 applies `resetOptions` to every reset | mended, with a browser test |
| A dialog was open again after Back and Forward, because Next.js keeps the page that was left | `FormDialog` and `ConfirmDialog` close when their page is left |
| A form with rows stopped `next build` | the skill says that it needs a `<Suspense>` |
| Workers wrote actions that took any value for the id | the id is part of the schema, and `signedInAction` checks it |
| All three workers with a whole app made a navigation, and the first one a button that says what its action refused | `MainNav` and `ActionButton` are in the template |
| A worker could not say at which row a refusal stands | `field: "parts.*.count"` |
| One worker put the repairs of a customer inside the customer, another one beside them: 3.1 seconds against 1.5 with a slow store | the skill says when a part stands inside another one, and when beside |
| The checkbox was stretched, and the font pointed to itself | mended in the template |
| The skill said "a plain `<form>`", and the check refused it | the skill names `ActionButton` |
| A store that broke while one part of a page was loading took the whole page away, with its navigation | `src/app/error.tsx` in the template: the navigation stays, and one can try again |
| All six workers wrote a day, a price, and the check of a typed number and a typed price by themselves, and five of them a component for links that filter. The sixth did not say which link was chosen | `Day`, `Money`, `ChoiceLinks` and `typed.ts` are in the template |
| A worker let an empty form go to the server, because the skill said that the rules of the business belong to the module | the skill says that the schema has every field that has to be filled in |
| The same worker handed `params` from the page to its components, which then fit no other page | the check refuses it |
| The commands of the first section, run in an empty folder, left three packages out that the parts of shadcn need | they are named. A project made with exactly these commands passes `pnpm check`, `next build` and its first browser test |

### Speed

- With a store that needs 1.5 seconds, the titles stand after 67 to 218 ms, and two parts beside each other are complete after 1.6 seconds, not after 3.
- A page loads 205 to 241 kB of JavaScript, compressed, and 153 kB of that are Next.js and React. A form adds about 53 kB: React Hook Form, Zod and the parts of Radix.
- Nothing is loaded from the browser: a page asks the business on the server, and `"use cache"` keeps what everybody sees.

### Tried and left out

- **Fields that find their form through a context:** a wrong name shows only in the browser. With `form={form}` it does not compile.
- **`FormDialog` with a function that gets `close`:** it cannot stand in a server component, so every dialog needs one more file.
- **Actions that check by themselves:** right in most files, and missing in one is enough.
- **A list of components in `AGENTS.md`,** as said above.

### Not tried

- A project with far more shared parts than the 36 of the first trial. There the names have to be good enough for `pnpm parts <word>`.
- Another model than DeepSeek V4.1 Flash, and a sign-in library.
- Approach B, built.

## The text of the skill

One `SKILL.md` of about 2,500 words, tried as a draft, with one section for each thing that a builder does:

1. **Connect:** six commands, for the scaffold, the packages with their versions, the parts of shadcn and the scripts.
2. **Look first, then make:** `pnpm parts`, and what to do when a part is there, nearly fits, only looks alike, or is missing.
3. **Where a component goes:** the question, the way of the imports, the files of a feature.
4. **A component that others can use again.**
5. **A page.**
6. **The host, and reading:** the door to the business, and what a query may keep.
7. **Forms and actions.**
8. **Tests and the report:** a browser test for what a person does, and a report that names what was used again, what is new and why none of the others did, what moved to `shared/`, and which files to read first.

`references/in-front-of-an-api.md` has the other two places for the business. What Next.js itself can do stands in `node_modules/next/dist/docs/`, and the skill repeats none of it. Other skills about React, Next.js or shadcn may be installed too, so it says in one line that it decides about folders, forms, dialogs and actions.

The project's `AGENTS.md` gets three lines: where the contract is, to read the skill before the first page, component, form or action, and to run `pnpm parts` before making a component.

## Left to the builder

- The names and order of the fields in `nextjs.json`, and the words of every message.
- Whether `check-parts.mjs` stays one file, and its tests: one planted fault for each line of the table above, and none in a clean project.
- How the evals of the skill look; the trial app and its hidden tests can become one.
- Hashes and versions as `AGENTS.md` of this repo says: `record_contract_versions.py`, `record_template_versions.py` for the core and for the new skill, `impact.py contract`, and `reviewed-against.json` in each skill that it lists.

The order: contract 2.1 with its tests, then the template of the skill, then `SKILL.md`, then one run of a fresh worker with the installed skill. Drafts of all three passed the trials above. The owner has them outside this repo, and the builder starts from them.

## Decisions to look at

Each of these was taken for the owner and can be taken back alone:

1. **The UI of a subject is not in its module,** but in `src/features/`. The contract keeps `presentation/` for HTTP and for commands.
2. **A feature never imports another one,** not even one small label. The page puts them together, or the part moves to `shared/`.
3. **An action has a frame of our own,** 25 lines, instead of the package `next-safe-action`.
4. **Dialogs are put together only in `shared/blocks/`.** A feature that needs another kind makes it there.
5. **The settings of Next.js 16.5 are on from the start:** Cache Components, Partial Prefetching and the React Compiler. A page then says with `<Suspense>` what it waits for, or `next build` stops.
6. **Tests of the UI run in a browser,** with `pnpm browser`, beside `pnpm check` and not in it, because it builds first: 5 seconds in the trial. A single component has no test of its own.
7. **The frame of the pages is plain.** Colours and shapes come from shadcn's `radix-nova`, and a project changes them in `globals.css`.
