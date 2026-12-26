"""Puts an earlier version of a plugin back under a new, higher version number. Doesn't commit.
python3 tools/undo.py PLUGIN GOOD_VERSION"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, good = sys.argv[1:3]
path = f"plugins/{name}"
manifest, notes = f"{ROOT}/{path}/.claude-plugin/plugin.json", f"{ROOT}/{path}/CHANGELOG.md"

def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout

if git("status", "--porcelain", "--", path):
    sys.exit("STOP: this plugin has unsaved changes. Commit or remove them first.")
# The newest commit on main's own line whose plugin.json had that version.
for commit in git("log", "--first-parent", "--format=%H", "origin/main", "--", path).split():
    old = subprocess.run(["git", "-C", ROOT, "show", f"{commit}:{path}/.claude-plugin/plugin.json"],
                         capture_output=True, text=True)
    if old.returncode == 0 and json.loads(old.stdout)["version"] == good:
        break
else:
    sys.exit(f"STOP: {name} {good} was never on main")
with open(manifest) as f:
    bad = json.load(f)["version"]
with open(notes) as f:
    log = f.read()
a, b, c = map(int, bad.split("."))
new = f"{a}.{b}.{c + 1}"
# --no-overlay also removes files the bad version added.
git("checkout", "--no-overlay", commit, "--", path)
with open(manifest) as f:
    m = json.load(f)
m["version"] = new
with open(manifest, "w") as f:
    json.dump(m, f, indent=2, ensure_ascii=False)
    f.write("\n")
head, rest = log.split("\n## ", 1)
with open(notes, "w") as f:
    f.write(f"{head}\n## {new}\nWent back to {good}. Undoes {bad}.\n\n## {rest}")
print(f"{name}: {good} is back as {new}. Check the diff, then release it as usual.")
