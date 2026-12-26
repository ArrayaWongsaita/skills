# Update a project

`scaffold.py` creates what is missing, replaces what the project has not changed, and never deletes a file. Its report:

| Key | Lists | What to do |
|---|---|---|
| `created`, `updated`, `unchanged` | files that are now equal to the template | nothing |
| `kept` | files that the project changed | compare each with its copy in `<skill>/template/`, and take over what is new there |
| `retired` | files that only an older template had | move what still uses them, then delete them |
| `package_json_lacks` | what a kept `package.json` does not have | copy it from `<skill>/template/package.json`, then run `pnpm install`; until then `pnpm check` runs fewer checks |
| `package_json_differs` | scripts that the project wrote differently | keep what the project added to a script, and take over what is new in the template's |
| `installed` | whether `pnpm install` ran | |

`src/modules/module-map.json` belongs to the project, so it stays under `kept` once the project has written in it. The contract, `docs/architecture/contract.md`, is always replaced; another document with that name stops the script. When the MAJOR version of the contract differs, the script stops and says what to do.
