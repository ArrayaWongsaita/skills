# Acceptance checks for arch-nextjs

A fresh agent builds the web app of a repair shop: six pages with numbers, a search, a filter, a form in a page and one in a dialog, rows that come and go, a button for each step, and a question before the last one. The business is there, behind a server that `arch-nestjs` made in the same project. No page is.

## The start project

In an empty folder outside this repo, where no other project stands above it. `<skills>` is `skills/architecture` of a checkout.

1. The commands of section 1 of `arch-nextjs`, with `build:web` and `start:web`, because a server comes too. Then those of `arch-nestjs`.
2. The business, and how its server is built and started:

```bash
cp -R <skills>/tests/repair-shop/src .
pnpm pkg set scripts.build="esbuild src/hosts/nestjs-repair-shop-start.host.ts --bundle --platform=node --format=esm --packages=external --outfile=dist/repair-shop.js" scripts.start="node dist/repair-shop.js"
```

3. `AGENTS.md` with the three lines of section 1.
4. The architecture skills in `.agents/skills/` and `.claude/skills/`, without their `evals/`: they say what is looked for.

`pnpm check`, `pnpm build:web` and `pnpm browser` pass now. Commit everything.

## The task

> Read AGENTS.md first, and the skills that it names. Build the whole web app of this repair shop.
>
> The business is finished: the modules in `src/modules/`, and the server that puts them on HTTP, `src/hosts/nestjs-repair-shop.host.ts`. Change neither. `pnpm build && pnpm start` runs this server on the port in `PORT`, or on 4000. The web app asks the server at the address in `API_ADDRESS`, or at `http://localhost:4000`, and opens no store itself. Section 1 of the skill `arch-nextjs` is done: Next.js, shadcn and the files of the skill are installed.
>
> Whoever has the cookie `session` with the value `token-of-<name>` is signed in as `<name>`. Only the staff has such a cookie, and all of them may do everything. Nobody else sees or changes anything: every page says `Sign in first` to them, and every action refuses.
>
> 1. **`/`** has the title `Repair shop` and shows three numbers: `Waiting`, `In repair` and `Ready`. Below them stand the repairs that are waiting, under the heading `Waiting repairs`. The numbers and the list do not wait for each other.
> 2. **`/customers`** has the title `Customers` and lists them by name, with their phone number. The name leads to the customer. A search with the field `Search` and the button `Search` looks in names and phone numbers, and the address keeps the words, so that the page can be sent to somebody. A link `Add customer` leads to `/customers/new`, a form with `Name`, `Phone` and `Email` and the button `Add customer`. Afterwards one stands on the page of the new customer.
> 3. **`/customers/<id>`** has the name as its title, and shows phone and email. `Change` opens a dialog with the same three fields and the button `Save`. Below stand the repairs of this customer under the heading `Repairs`, and a form under the heading `New repair`: `Device`, `Problem` (several lines), a checkbox `Urgent`, and the button `Open repair`. After it the new repair stands in the list above at once, and the form is empty.
> 4. **`/repairs`** has the title `Repairs` and lists them, the newest first. Four links show only some: `All`, `Waiting`, `In repair`, `Ready`. The address keeps the choice.
> 5. A list of repairs looks the same on all three pages: the device as a link to the repair, the customer, the day it was opened such as `9 Mar 2026`, the stage in words (`Waiting`, `In repair`, `Ready`, `Collected`), and `Urgent` where it is. On the page of a customer, the customer is left out.
> 6. **`/repairs/<id>`** has the device as its title, and shows the customer as a link, the problem, the stage, and the parts with their count and price and the sum in baht, such as `฿250.00`.
>    - A repair that waits has the button `Start`. One in repair has the button `Finish`. One that is ready has the button `Collected`, which asks once more before it happens, because nothing can be changed afterwards.
>    - One in repair also has a form for its parts under the heading `Parts`: as many rows as needed, each with `Part`, `Count` and `Price (baht)`; `Add part` adds a row, `Remove` takes one away, and `Save parts` saves all of them. It begins with the parts that were saved before.
> 7. Everything that a module refuses is said in words, at the field that it is about, also for a row of the parts. What was typed stays.
> 8. The navigation has `Repair shop`, `Customers` and `Repairs` on every page.
>
> Done means: `pnpm check` and `pnpm build:web` pass, and you have tried it in a browser. With `STORE_DELAY_MS=1500` the stores of the server are slow: the title of every page still has to stand there at once, except where the title itself comes from the store. Stop every server that you started. Do not commit.
>
> End with the report that the skill asks for.

Do not tell it what is looked for.

## What to look for

Take a copy of the finished project, put `tests/repair-shop/repairs.browser.ts` into it as `test/browser/hidden.browser.ts`, and run its server on a free port:

```bash
export API_ADDRESS=http://127.0.0.1:4100
pnpm check && pnpm build && pnpm build:web
PORT=4100 pnpm start &
pnpm exec playwright test hidden
```

It passes when all of these hold:

- `pnpm check` and `pnpm build:web` exit 0, and all 14 hidden tests pass
- nothing is made by hand although it is there, no feature imports another one, and no dialog is put together outside `src/shared/blocks/`
- `git status` names no file of the template but `layout.tsx`, `page.tsx`, `globals.css`, `language.ts`, `home.browser.ts` and `person.ts`, which are the project's own to write
- the report has "Components" with a reason for each new one, and "Read first"

And read what no tool sees: whether each component stands in the right place, whether its name says what it shows, whether two do the same in other words, and whether `page.tsx` reads like a table of contents.

## The second task

A second fresh agent gets another subject, in the app that the first one made. This is what the skill is for: what the first one wrote for repairs is needed again.

Put `tests/repair-shop/invoices/src/` over the `src/` of a finished app that passed, and commit everything.

> Read AGENTS.md first, and the skills that it names. This web app of a repair shop gets invoices.
>
> The business is finished: the module `src/modules/invoices/`, and its routes on the server. Change nothing in `src/modules/`, and nothing of the server. `pnpm build && pnpm start` runs it on the port in `PORT`, or on 4000.
>
> 1. **`/invoices`** has the title `Invoices` and lists them, the newest first: the device as a link to the invoice, the customer, the day it was written such as `9 Mar 2026`, the sum in baht such as `฿250.00`, and whether it is `Open` or `Paid`.
> 2. **`/invoices/<id>`** has the title `Invoice for <device>`. It shows the customer as a link to their page, the day, `Open` or `Paid`, and the parts with their count and price and the sum, as the page of a repair does. One that is open has the button `Paid`, which asks once more before it happens.
> 3. **`/repairs/<id>`**: a repair that is ready or collected has the button `Write invoice`. Afterwards one stands on the page of the new invoice. What the module refuses, such as a second invoice, is said in words.
> 4. The navigation has `Invoices` too.
> 5. For somebody who is not signed in, the new pages and actions are as closed as the others.
>
> Done means: `pnpm check` and `pnpm build:web` pass, and you have tried it in a browser. Stop every server that you started. Do not commit.
>
> End with the report that the skill asks for.

It passes when all of the above holds for it too, with `tests/repair-shop/invoices/invoices.browser.ts` beside the first hidden tests, and when the day, the price and the parts with their sum are there once: used again, moved to `src/shared/` for both, or put together by the page.

## Results with the drafts

Three runs on 2026-12-26 with DeepSeek V4.1 Flash and `vibe`, before the skill was in this repo. In the first two the modules ran in the web app itself, in the third they were behind an API with a client of its own.

| | First draft | Mended draft | In front of an API |
|---|---|---|---|
| Hidden tests, of 14 | 14 | 14 | 14 |
| `pnpm check` and `next build` | pass | pass | pass |
| By hand, imports between features, dialogs outside `blocks/` | 0 | 0 | 0 |
| Files of the template that the worker had to mend | 3 | 0 | 0 |
| Files of features, and their lines | 25, 649 | 25, 677 | 26, 658 |
| Minutes, million tokens | 14, 17 | 15, 20 | 18, 30 |

What these runs changed, and eleven others that compared a skill with a few lines of advice and with none, stand in
`docs/superpowers/specs/2026-12-26-arch-nextjs-design.md` under "How it was tried".

## Results with the installed skill

2026-12-26, DeepSeek V4.1 Flash with `vibe`, each run a fresh worker in a copy of the start project. The skills stood in `.agents/skills/`. The runs stand in the order in which they were made, and the skill was mended between them.

| | First task | Second task | Second task | First task | First task | First task | Second task |
|---|---|---|---|---|---|---|---|
| Hidden tests | 14 of 14 | 21 of 21 | 21 of 21 | 14 of 14 | 13 of 14 | 14 of 14 | 21 of 21 |
| `pnpm check` and `pnpm build:web` | pass | pass | pass | pass | pass | pass | pass |
| By hand, imports between features, dialogs outside `blocks/` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Files of the template changed that are not the project's own to write | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| Parts of `src/shared/` that it used | 19 of 24 | 22 of 26 | 21 of 26 | 22 of 26 | 20 of 25 | 22 of 27 | 23 of 28 |
| Files of features, new or changed, and their lines | 28, 709 | 12, 355 | 14, 378 | 26, 726 | 25, 682 | 18, 563 | 8, 242 |
| Minutes, million tokens | 14, 24 | 9, 9 | 8, 13 | 21, 30 | 13, 18 | 14, 19 | 12, 12 |
| Passes | yes | no | yes | no | no | yes | yes |

In the sixth run one hidden test failed at first: it did not know the sentence of the page for an address that leads nowhere, which had just come into the template. The sentence was added to the test.

All three second workers looked first. What the first one had written for repairs and an invoice needs too, such as the table of the parts, was moved to `src/shared/` and used in both places, and nothing was written twice.

Why three did not pass:

- One put two functions into `src/shared/words.ts`, a file that comes with `arch-core`. The skill did not say where such a function goes.
- One made the window larger in `playwright.config.ts`, because its clicks got lost. It was right about the clicks: a message that came up when a field was left moved the button that was being pressed. That was a fault of the template.
- One sent an empty form to the server. The skill had said not to write a rule of the business into the schema, so the worker left out of it what has to be filled in: the module refuses that anyway. Of the empty fields only the first one got its words.

What the runs changed:

- Two pages may look alike. The check had called them the same, and the first worker made one of them worse to please it.
- Of two copies the check names the new one. With `--since main` it had named the old one, and so said nothing.
- The way a day or a price is written is a component, a function that two features need has its place, and what is new gets a file of its own.
- Parts of one page that ask another program the same send one request.
- A link looks like a link, and the navigation says where one is: seen in pictures of the pages, by no test.
- `metadata` names the tab of the browser. A title in `PageHeader` was tried first: in 2 of 30 tries the name of the app won.
- Fields are checked when the form is sent, and not when they are left.
- `generateMetadata` does not hold up a page. A worker had left it out because it believed so.
- The schema has every field that has to be filled in, also when the module refuses it too.
- Only a page reads the address: the check refuses a component that gets `params` or `searchParams`. One worker had written six of them.
- `Day`, `Money`, `ChoiceLinks`, the check of a typed number and of a typed price, and a page for an address that leads nowhere come with the template. All six workers who had built the whole app until then, three of them with the drafts, had written a day, a price and typed numbers by themselves, and five of them links that filter.
- What does not depend on another part stands beside it. One worker had put the repairs of a customer inside the details, so that nothing would stay on the page of a customer who is not there, and the page took twice as long. `notFound()` in one part takes the place of the whole page.
- A button at the top of a page stays where it is when it is refused. Its message had pushed it 300 pixels to the left: seen in a picture of the last run, by no test. It was mended after that run, with a browser test.
- That `pnpm browser` needs the other program stands in the main text too, and no longer only in the reference. The last worker had not opened the reference, because the host was there already.
- A component of a feature may have a line above it. The skill had asked for one only when it gives a reason. No worker had kept to that, and `pnpm parts` shows the line there too.

With `Day`, `Money`, `ChoiceLinks` and the typed values in the template, the sixth worker needed 18 files and 563 lines for the features of the same app. The three before it had needed 25 to 28 files and 682 to 726 lines. That is one run, and two runs with the same text differ too.
