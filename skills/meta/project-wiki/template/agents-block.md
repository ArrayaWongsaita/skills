<!-- BEGIN:project-wiki (written by the project-wiki skill; edit outside this block) -->
## Project wiki

`{wiki}/` keeps what the code cannot tell you: rules, decisions with their reasons, and what went wrong before.

- **Before you change code,** run `python3 {wiki}/wiki.py for <files you will touch>` once and read the pages it names. For any other question, start at `{wiki}/index.md`.
- **When a page and the code disagree:** under Rules the page is right. Under every other heading the code is right, and the page needs a fix.
- **Before you finish,** put what you learned in the page of that part: a rule from the user, a decision and its reason, an attempt that failed. Change the text that is there; do not add a log. Then run `python3 {wiki}/wiki.py check`, compare each page it lists with the code, and run `python3 {wiki}/wiki.py checked <page>`.
- **Never in the wiki:** work status, secrets, what the code already says.
- Project knowledge goes here, not in your private memory: other agents cannot read that.
<!-- END:project-wiki -->
