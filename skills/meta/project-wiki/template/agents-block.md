<!-- BEGIN:project-wiki (written by the project-wiki skill; edit outside this block) -->

## Project wiki

`{wiki}/` keeps what the code cannot tell you: rules, decisions with their reasons, and what went wrong.

- **Before you change code,** run `python3 {wiki}/wiki.py for <files you will touch>` once and read the pages it names. For any other question, start at `{wiki}/index.md`.
- **When a page and the code disagree:** under Rules the page is right. Under every other heading the code is right: fix the page.
- **Before you finish,** run `python3 {wiki}/wiki.py check`. Compare each page it lists with the code, correct what is no longer true, and run `python3 {wiki}/wiki.py checked <page>`.
- **When you work for another agent,** leave that to it: change nothing in `{wiki}/`, and end your reply with a `Wiki:` line for each thing to add or correct. **When one works for you,** say so in your message, and write the pages yourself.
- **Add a line only** for what the next agent would get wrong after reading the code: a rule from the user, a decision and its reason, an attempt that failed. Most tasks add nothing.
- **Never in the wiki:** work status, such as what was left for later (say that in your reply), secrets, what the code or a document already says, or a reason nobody gave you: write "reason not known" instead.
- Put project knowledge here, not in your private memory.

<!-- END:project-wiki -->
