---
name: arch-nextjs
description: Use when an architecture project gets a Next.js web app, or when that app gets a page, a component, a form or a Server Action, when two components look alike, or when a page is slow or hard to review.
---

# Next.js

A page is put together from parts, and most of them are there already. `page.tsx` reads like a table of contents: every line of it leads to one component with one job, and nothing is made twice. The business stays in the modules, or in an API: no component decides about it.

The contract, `docs/architecture/contract.md`, says where a file goes. `node_modules/next/dist/docs/` has the documentation of the installed version, which is newer than what you remember: look there before you use something of Next.js that is not on this page. Other skills about React, Next.js or shadcn may be installed too: they help with what this page leaves open, and this page decides about folders, forms, dialogs and actions.

## 1. Connect

```bash
python3 <arch-core>/scripts/scaffold.py <project>
python3 <arch-core>/scripts/scaffold.py <project> --from arch-nextjs
pnpm add next@16.5.3 react@19.3.1 react-dom@19.3.1 server-only react-hook-form@7.94.0 @hookform/resolvers@7.0.29 zod@4.6.7
pnpm add shadcn@4.24.1 tw-animate-css radix-ui class-variance-authority lucide-react cn
pnpm add -D tailwindcss@4.3.5 @tailwindcss/postcss@4.3.5 babel-plugin-react-compiler@1.0.0 eslint-plugin-react-hooks@7.1.1 @types/react @types/react-dom @playwright/test@1.66.1
pnpm exec shadcn add --yes button input textarea native-select checkbox field card badge skeleton table dialog alert-dialog
pnpm pkg set scripts.dev="next dev" scripts.build="next build" scripts.start="next start" scripts.parts="node scripts/parts.mjs" scripts.browser="next build && playwright test"
```

- **The first command** makes a new project, or brings one up to date that is there. Do what its report says about `package.json` before you go on.
- **A `build` and a `start` that are there,** such as those of a server, stay. Leave the two out of the last command, and run `pnpm pkg set 'scripts["build:web"]=next build' 'scripts["start:web"]=next start'`.
- **The project's `AGENTS.md`** gets these lines, because a skill that nobody names is often not opened:

```markdown
- `docs/architecture/contract.md` says where a file goes, and which file may import which.
- Before the first page, component, form or Server Action, read the skill `arch-nextjs`.
- Before you make a component, run `pnpm parts`: it lists those that are there, and when to use each.
```

What comes with it, besides the settings of Next.js, Tailwind and shadcn:

| Folder | Has |
|---|---|
| `src/app/` | the frame of all pages. Yours to write: the name of the app and a `MainNav` in `layout.tsx`, and the colours in `globals.css` |
| `src/shared/ui/` | what shadcn makes. Do not write there by hand |
| `src/shared/blocks/` | parts put together from `ui/`: `PageHeader`, `EmptyState`, `Day`, `Money`, `ChoiceLinks`, `ActionButton`, `ConfirmDialog`, `FormDialog` and others |
| `src/shared/form/` | `useActionForm`, `Form`, the fields, `SubmitButton`, and the frame of a Server Action. Yours to write: `language.ts`, in which language days and prices are written, and what the parts say by themselves, such as "Cancel" |
| `scripts/` | `pnpm parts`, the list of all components, and what `pnpm check` looks for in them |
| `test/browser/` | what a person does, tried in a browser with `pnpm browser` |

## 2. Look first, then make

```bash
pnpm parts            # every component: what it takes, and when to use it
pnpm parts dialog     # those that have to do with a word
```

Run it before you make a component, and again when you think that you need a second one like it.

| It is there | Do |
|---|---|
| and fits | use it |
| and nearly fits | give it `children` or a `variant`, when every other place can still use it as it is |
| in a feature, and a second feature needs it for the same reason | move it to `src/shared/`, take the words of the business out, and use it in both places |
| and only looks alike, but changes for another reason | leave both, and say why above the new one, with the name of the other |
| not at all | make it, in the place that the next section says |

`pnpm check` finds a component that was made by hand although it is there, one that is nearly the same as another, one of a feature that nobody uses, and one in `src/shared/` that does not say when to use it. Dialogs are put together in `src/shared/blocks/` only: `FormDialog` and `ConfirmDialog` are there, and another kind is made beside them.

An app with old pages hears about all of them at once. Write `node scripts/check-parts.mjs --since main` into its `architecture/stacks/nextjs.json`, and it hears only about what stands in files that were changed since `main`.

## 3. Where a component goes

Ask one question: **does it still mean something without the words of the business?**

| Answer | Place | Example |
|---|---|---|
| yes, and shadcn has it | `src/shared/ui/`, with `pnpm exec shadcn add <name>` | `Button`, `Table` |
| yes | `src/shared/blocks/`, or `src/shared/form/` for a field | `EmptyState`, `Money`, `Day`, `TextField` |
| no | `src/features/<subject>/` | `BorrowForm`, `LoanStatus` |
| only this one page needs it | beside its `page.tsx` | `order-side-menu.tsx` |

- **How a day or a price is written is a component too:** with `<Day value={from} />` it looks the same everywhere.
- **A function that two features need** stands in `src/shared/<name>.value.ts`, where the rules of `domain/` hold.
- **What is new gets a file of its own.** One that came with a skill, such as `src/shared/words.ts` or a block, is not brought up to date any more once it was changed.

Imports go one way: `src/app/` > `src/features/` > `src/shared/`. A feature never imports another feature. When a page shows both, the page puts them together:

```tsx
<EquipmentDetails equipmentId={equipmentId}>
  <Suspense>
    <BorrowSection equipmentId={equipmentId} />
  </Suspense>
</EquipmentDetails>
```

`children` load after the part that they stand in, and only when it shows them: that is right for what depends on it, such as this form, which is there only while the equipment is offered. Everything else goes beside it, in a `<Suspense>` of its own, and both load at the same time: the loans of a customer do not wait for the customer. An id that leads nowhere is no reason to put one inside the other, because `notFound()` in one part takes the place of the whole page.

A part that has to know something about the subject of another feature, such as whether a repair is ready, asks for it in the queries of its own feature. In front of another program, the same request is sent once for a page.

A feature has these files, and a reviewer finds each by its name:

| File | Has |
|---|---|
| `<component>.tsx` | one component that others use, with its skeleton, and small ones that only it needs |
| `<subject>.queries.ts` | what the feature reads, and how long it may be kept |
| `<subject>.actions.ts` | what it changes: the Server Actions |
| `<subject>.schema.ts` | what may be typed into its forms |
| `<subject>.labels.ts` | the words for values that the business only has names for |

## 4. A component that others can use again

- **It is a function with a name, exported where it is written:** `export function LoanStatus(…)`. `pnpm parts` and the check find only these.
- **It takes only what it shows,** `name` and `until`, under the names that a reader expects. In `src/shared/` these are plain values. A component of a feature may take a whole view when it shows most of it.
- **`children` instead of switches.** `<EmptyState title="…">` with a link inside fits every page. `hasLink`, `linkText` and `linkTarget` fit one.
- **`variant` for another look, another component for another structure.** Adding and changing are two components around one form, not `mode="edit"`.
- **It has no margin.** The parent sets the distances, with `gap`.
- **It says how things are with one value,** `status: "open" | "returned"`, and not with several that can be true together.
- **In `src/shared/` it knows nobody:** no module, no host, no query, no action. What it has to do comes in as a prop called `action`, or one that ends with `Action`.
- **One line above it says when to use it:** `/** Asks once more before something that cannot be taken back. */` That line is what the next one finds. In a feature it is needed only where the name and the props leave something open, such as when `children` are shown.

Split a component when a part has data, a state or a second user of its own. Its length alone is no reason.

## 5. A page

```tsx
// src/app/loans/page.tsx
import type { Metadata } from "next";
import { Suspense } from "react";
import { MyLoans } from "#features/loans/my-loans";
import { PageHeader } from "#shared/blocks/page-header";
import { TableSkeleton } from "#shared/blocks/table-skeleton";

export const metadata: Metadata = { title: "My loans" };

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

- **The page itself is not `async`.** So its title is there at once, before any data. `params` and `searchParams` are promises, and the `<Suspense>` stands around them: `<Suspense fallback={…}>{params.then(({ equipmentId }) => <EquipmentDetails equipmentId={equipmentId} />)}</Suspense>`. Inside `.then` it comes too late, and `next build` stops. What stands in the address can be missing or there twice: read it with `textFrom` of `#shared/http`. Only a page reads it: a component that takes `equipmentId` fits other pages too, and one that takes `params` does not.
- **What one chooses stands in the address,** and in no state: a filter, an order, a tab, the next fifty rows. So a page can be sent to somebody, and Back works. `<ChoiceLinks name="stage" choices={STAGES} />` makes such links. A search is a `Form` of `next/form`. It sends only its own fields, so a choice beside it goes along in one of them: `{stage && <Input type="hidden" name="stage" value={stage} />}`.
- **`metadata` is the title of the tab.** Where it comes from data, such as a name, write `generateMetadata`, and ask the same query as the section: the page does not wait for it.
- **A `Link` looks like one without a class,** and one that looks like a button is `<Button asChild><Link href="…">…</Link></Button>`.
- **Every part that waits has its own `<Suspense>`,** with something of about its height, so that nothing jumps: `TableSkeleton`, or one `<Skeleton className="h-48 w-full" />` of `#shared/ui`.
- **A section loads, a card shows.** `MyLoans` is an async component: it asks its query, says what happens without data, and hands plain values to components that know nothing about loading. Those are the ones that are used again.
- **`"use client"` stands only where the browser has something to do,** such as a click, typing or a timer, and as low as possible: `ExtendLoanForm`, and not the table around it. A plain link and `<details>` need none.
- **A part that breaks** ends at `src/app/error.tsx`: the navigation stays, and one can try again. Do not catch errors in a component. Where the rest of the page has to stay, such as on a start page with many parts, `catchError` of `next/error` makes a boundary for one part: write it in `src/shared/blocks/`.
- **A page is slow** when a part waits inside another one that it does not need, when it has no `<Suspense>` of its own, or when a list that everybody sees is asked again each time (section 6).

## 6. The host, and reading

```ts
// src/hosts/nextjs-lending.host.ts
import "server-only";
import { cookies } from "next/headers";
import { actionFor } from "#shared/form/action";
import { createLendingModules, openLendingStores } from "./lending.modules";

export type { EquipmentModule, EquipmentView } from "#modules/equipment/equipment.public-api";
export type { LoansModule, LoanView } from "#modules/loans/loans.public-api";

// Why: Next.js loads this file more than once, and again after every edit. Only the stores are kept, so that a rule that was edited counts at once.
const keptByTheProcess = globalThis as { lendingStores?: ReturnType<typeof openLendingStores> };

const lending = () => createLendingModules((keptByTheProcess.lendingStores ??= openLendingStores()));

export const equipmentModule = () => lending().equipment;
export const loansModule = () => lending().loans;

/** Who is signed in, or null. */
export async function signedInPersonId(): Promise<string | null> {
  const token = (await cookies()).get("session")?.value ?? "";
  // Pretended: this believes whoever writes the cookie. A real app asks its sessions here, whose token it is.
  return token.startsWith("token-of-") ? token.slice("token-of-".length) : null;
}

export const signedInAction = actionFor(signedInPersonId);
```

It is the only door to the business: components get the types of the views from it with `import type`, and only the queries and actions of a feature ask its modules. Who is signed in, a component may ask too. When the business is in another program, such as a server of this project or an API, read `references/in-front-of-an-api.md`: only this file changes.

```ts
// src/features/loans/loans.queries.ts
import "server-only";
import { loansModule, signedInPersonId } from "#hosts/nextjs-lending.host";
import { isMissing } from "#shared/words";

/** The loans of who is signed in, the newest first, or null when nobody is. */
export async function findMyLoans() {
  const borrowerId = await signedInPersonId();
  if (isMissing(borrowerId)) return null;
  return loansModule().listLoans({ borrowerId });
}
```

```ts
// src/features/equipment/equipment.queries.ts
/** Everybody sees the same equipment, and only our actions change it. So it is kept until one of them calls `updateTag("equipment")`. */
export async function findEquipment(asked: { words: string; kind: string }) {
  "use cache";
  cacheTag("equipment");
  return equipmentModule().listEquipment(asked);
}
```

- **The sign-in above is only pretended,** so that there is something to try. Before real people come, `signedInPersonId` asks where the sessions are kept, and nothing else changes. Until then the report says so.
- **Who may see it is asked in every query,** and never only in a layout or in `src/proxy.ts`: a layout does not run again when one goes from page to page, and neither knows which data a page shows. A query without that question says above it that everybody may see this, and why. `pnpm check` finds one that has neither.
- **An app with a page to sign in** sends everybody else there, from the host: `export const signedInOrSent = async () => (await signedInPersonId()) ?? redirect("/sign-in");`. The queries ask with it, so they have no `null`, and no section says "sign in first". An action goes on with `signedInAction`: it answers, and what was typed stays. The page itself has an ordinary form with an `openAction`. That one asks the module for a token, keeps it with `(await cookies()).set("session", token, { httpOnly: true, secure: true, sameSite: "lax", path: "/" })`, and ends with `redirect("/")`.
- **Who has a role,** such as the staff, gets a function and an action of their own: `signedInStaffId`, and `staffAction = actionFor(signedInStaffId)`. The check knows such a function by its name, which begins with `signedIn`.
- **An id that leads nowhere** ends in the query: `if (isRejected(shown)) notFound();`, and `return shown.value;` below it. The components then never see a refusal. The status stays 200, because the page is on its way already: Next.js marks it `noindex`.
- **What everybody sees, and only this app changes, is kept,** as in the second query, and `updateTag("equipment")` stands in every action that changes it. What belongs to one person, or changes elsewhere too, is asked each time. A function with `"use cache"` cannot read the cookie: when only those who are signed in may see it, the query asks who is there, and then a second function below it, which is kept.
- **What the browser asks for while somebody types,** such as the names in a long list, comes from a `route.ts` in `src/app/api/`, which asks a query. An action only changes.

## 7. Forms and actions

A form is three things: a schema, a component and an action.

```ts
// src/features/loans/loans.schema.ts
const day = z.string().min(1, "Choose a day");

export const borrowSchema = z.object({ equipmentId: z.string(), from: day, until: day, purpose: z.string().trim().min(1, "Say what you need it for") });

export type BorrowFields = z.input<typeof borrowSchema>;
```

```tsx
// src/features/loans/borrow-form.tsx
"use client";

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
// src/features/loans/loans.actions.ts
"use server";

const BORROW_REFUSALS: RefusalWords<LoansModule["borrowEquipment"], BorrowFields> = {
  "equipment-is-unknown": { says: "This equipment is not offered any more." },
  "purpose-is-blank": { field: "purpose", says: "Say what you need it for" },
  "period-is-invalid": { field: "until", says: "The last day is before the first one" },
  "period-is-in-the-past": { field: "from", says: "This day is over" },
  "period-is-too-long": { field: "until", says: "At most 14 days" },
  "equipment-is-taken": { field: "from", says: "Somebody else has it on these days" },
};

export const borrowEquipment = signedInAction(borrowSchema, async (asked, borrowerId) => {
  const borrowed = await loansModule().borrowEquipment({ ...asked, borrowerId });
  if (isRejected(borrowed)) return refusedWith(BORROW_REFUSALS[borrowed.reason]);
  redirect("/loans");
});
```

- **An action is an address that anybody can call,** also without the page and with other values. `signedInAction` asks who is there and checks every value with the schema before a line of yours runs, so the id of the thing belongs into the schema too. What the module can find out itself, such as who is asking or what a loan costs, never comes from the browser. When everybody may call it, such as for signing up, it is an `openAction`.
- **The schema says what has to be filled in,** with `.min(1, "Say the name")`, also when the module refuses it too: all that is missing shows at once, and nothing is sent. The action checks with the same schema again, because the browser can be left out. What only the business knows, such as the longest loan or a name that is taken, stays in the module.
- **What is typed is text,** a number, a day and a price too. The schema makes of it what the module wants, under the name that the module has for it, so the action passes `asked` on as it is: `z.object({ count: wholeNumber, priceSatang: satangFromBaht })`, both from `#shared/form/typed`, which has `bahtFromSatang` for the start values too. Others are made in the same way, with `.regex(…).transform(…)`.
- **`RefusalWords` has a line for every reason** that the module can refuse with, and does not compile without it. What has no field stands above the button.
- **What is shown next** stands last in the action: `updateTag(…)` for what a query keeps, `refresh()` for what is asked each time, and `redirect(…)` when the person goes on to another page.
- `useActionForm` keeps what was typed after a refusal, goes to the first wrong field, sends once for two clicks, and is empty again after saving. Do not write any of this a second time, and do not use `useForm` yourself.
- **A form in a dialog** needs no code of its own, also in a server component. The dialog closes when the form has saved:

  ```tsx
  <FormDialog trigger={<Button variant="outline">Extend</Button>} title="Keep it longer">
    <ExtendLoanForm loanId={loanId} until={until} />
  </FormDialog>
  ```
- **Adding and changing** have the same fields: `EquipmentForm` gets `startValues` and `saveAction`, and `ChangeEquipmentForm` is the same form with the id: `` saveAction={(values) => changeEquipment({ equipmentId, ...values })} ``.
- **A field that depends on another one:** `const kind = useWatch({ control: form.control, name: "kind" })`, and `{kind === "other" && <TextField … />}`.
- **Rows that come and go:** `useFieldArray({ control: form.control, name: "parts" })`. A `<Button onClick>`, such as one that adds a row or takes one away, always has `type="button"`: Enter in a field would press it otherwise. A field of a row is `` name={`parts.${place}.count`} ``. In the words it is `field: "parts.*.count"`, and the action says which row: `refusedWith(PARTS_REFUSALS[noted.reason], noted.details.place)`. Put such a form in a `<Suspense>`: the library makes random ids for the rows, and `next build` stops at them otherwise.
- **A single button needs no form:** `<ActionButton action={startRepair.bind(null, { repairId })}>Start</ActionButton>`, and `ConfirmDialog` in the same way for what cannot be taken back. Both say what the action refuses.

## 8. Tests and the report

`test/browser/<subject>.browser.ts` has a test for everything that a person does: once until it is saved, once refused at its field, and once for somebody who may not. `pnpm browser` builds the app and runs them in the Chrome of this machine. It starts only this app: when the business is in another program, start that one first. A single component needs no test of its own: it is tried with the page that it stands on.

`whatIsSeen(page)` in `person.ts` finds fields, buttons, links, headings and texts that a person sees: Next.js keeps pages that were left, hidden, in the document. Put beside it what several tests need, such as `signedInAs(page, name)` with the cookie that the host reads.

Look at every page yourself before you say that it is done, with a slow store too: the title has to stand there at once.

End the report with this part:

```
Components
- used again: <those of src/shared/, and those of a feature that stand on several pages>
- new: <each one, where it is, and why none of the others did>
- moved to src/shared/: <each one, and who uses it now>
Pretended: <what has only a stand-in, such as the sign-in, and where the real one goes in>
Read first: <the files that a reviewer opens first>
```

## Reporting problems with this skill

When a script, a check or a rule here is wrong or does not fit, note at once what happened and where. At the end, offer once to report the notes with the `report-skill-issue` skill, or list them in your report when it is not installed.
