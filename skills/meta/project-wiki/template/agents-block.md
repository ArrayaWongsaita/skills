<!-- BEGIN:project-wiki (written by the project-wiki skill; edit outside this block) -->

## Project wiki

`{wiki}/` keeps what the code cannot tell you: rules, decisions with their reasons, and what went wrong.

- **Before you change code or answer a question about it,** run `python3 {wiki}/wiki.py for "<what you will do, and other words for the things it touches>" <files you will touch, if you know them>`. Run it again when the work reaches other files.
- **When a page and the code disagree:** under Rules the page is right. Under every other heading the code is right: fix the page.
- **Before you finish,** run `python3 {wiki}/wiki.py check` and do what it asks.
- **When you work for another agent,** change nothing in `{wiki}/`: end your reply with a `Wiki:` line for each thing to add or correct. **When you give work to another agent,** tell it to do just that, and write the pages yourself, from its reply and from what the user said.
- **Add a line, or widen one,** when the user gave a rule or a reason that the code cannot show, or something failed that the next agent would try again, even if no code changed. Otherwise add nothing: explain your own choices in the code.
- **Never in the wiki:** work status, secrets, what a document already says, or a reason nobody gave you: write "reason not known" instead.
- Put project knowledge here, not in your private memory.

<!-- END:project-wiki -->
