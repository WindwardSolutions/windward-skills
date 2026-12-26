# Rules for this library

**`main` is live.** Whatever is on `main` reaches every client who has that skill. This repository is public, and so is its whole history.

1. Never commit or push to `main`. Work on a branch and open a pull request. **Only the owner merges**, after trying the zip in their own Claude.
2. No customer names, people, records, rates, loads or rules specific to one customer, in files, commit messages, branch names or pull requests. Practice data is made up. Skills ask for a customer's settings instead of having them built in.
3. Every change to a skill raises `version` in its `plugin.json` and adds a short plain-language entry to its `CHANGELOG.md`. Without a new version number, clients may not get the change. Set the version only in `plugin.json`.
4. Never rename a plugin or its folder. It breaks existing installs.
5. No top-level `bin/` folder in a plugin. Claude refuses to install it.

## Releasing
1. Branch, change, raise the version, add the change note.
2. `python3 tools/check.py --base origin/main --private-words FILE`. FILE is a list of customer words kept **outside** this repository, one per line.
3. `python3 tools/make_zip.py PLUGIN` makes `dist/PLUGIN-VERSION.zip`. The owner uploads it in Claude (Customize, Plugins, Add, Upload plugin), tries the practice, then removes it.
4. Open the pull request. The owner merges it.
5. Rerun step 2 after the merge. If it finds an email address in the history, the owner's GitHub setting "Keep my email addresses private" is off.
6. Tag the merged commit: `git tag PLUGIN--vVERSION && git push origin PLUGIN--vVERSION`.

## Undoing a release
`python3 tools/undo.py PLUGIN GOOD_VERSION` puts the good version's files back under a new, higher version number. Going back to the old number could leave clients on the bad copy. Then release it like any other change.
