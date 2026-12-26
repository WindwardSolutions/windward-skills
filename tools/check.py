"""Checks the library before a release. Changes nothing.
python3 tools/check.py [--base origin/main] [--private-words FILE]"""
import argparse, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATTERNS = {
    "email address": re.compile(
        r"(?<![\w.+-])(?!noreply@)[\w.+-]+@(?!example\.com|users\.noreply\.github\.com)[\w-]+\.[a-z]{2,}", re.I),
    "phone number": re.compile(r"(?<![\d-])\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)"),
    # Made-up practice numbers start with 000, which is never a real one.
    "Social Security number": re.compile(r"\b(?!000)\d{3}-\d{2}-\d{4}\b"),
    "private project link": re.compile(r"(drive|docs)\.google\.com|/mnt/project[-]files|cmsg[_]|chan[_]"),
}

def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, errors="replace")

def number(v):
    return tuple(map(int, v.split("."))) if re.fullmatch(r"\d+\.\d+\.\d+", v or "") else None

def find_private(label, text, words):
    out = [f"{label}: {k}" for k, rx in PATTERNS.items() if rx.search(text)]
    # Report the word's line in the list, not the word, so output can be shared.
    return out + [f"{label}: private word from line {n}" for n, w in words
                  if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.I)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--private-words")
    o = ap.parse_args()
    bad, words = [], []
    if o.private_words:
        with open(o.private_words) as f:
            words = [(n, w.strip()) for n, w in enumerate(f, 1) if w.strip()]
    if o.base and git("rev-parse", "--verify", o.base + "^{commit}").returncode:
        sys.exit(f"STOP: {o.base} not found")

    with open(f"{ROOT}/.claude-plugin/marketplace.json") as f:
        entries = json.load(f)["plugins"]
    listed = {e["name"] for e in entries}
    folders = set(os.listdir(f"{ROOT}/plugins"))
    for name in sorted(listed ^ folders):
        bad.append(f"{name}: must be both a folder in plugins/ and listed in marketplace.json")
    for e in entries:
        if "version" in e:
            bad.append(f"{e['name']}: version belongs only in plugin.json")
        if e["source"] != f"./plugins/{e['name']}":
            bad.append(f"{e['name']}: source should be ./plugins/{e['name']}")
    for name in sorted(listed & folders):
        d = f"{ROOT}/plugins/{name}"
        with open(f"{d}/.claude-plugin/plugin.json") as f:
            m = json.load(f)
        v = m.get("version")
        if m["name"] != name:
            bad.append(f"{name}: plugin.json has a different name")
        if not number(v):
            bad.append(f"{name}: version must look like 1.2.3")
        with open(f"{d}/CHANGELOG.md") as f:
            if f"\n## {v}\n" not in f.read():
                bad.append(f"{name}: no CHANGELOG entry for {v}")
        if os.path.exists(f"{d}/bin"):
            bad.append(f"{name}: a bin/ folder stops Claude from installing it")
        if o.base:
            path = f"plugins/{name}"
            changed = git("diff", "--name-only", o.base, "--", path).stdout or \
                git("ls-files", "--others", "--exclude-standard", "--", path).stdout
            old = git("show", f"{o.base}:{path}/.claude-plugin/plugin.json")
            if changed and old.returncode == 0:
                before = json.loads(old.stdout)["version"]
                if number(v) and number(v) <= number(before):
                    bad.append(f"{name}: changed, but {v} isn't higher than {before}")

    # Files as they are now, then every version ever committed: public history is public too.
    for p in git("ls-files", "--cached", "--others", "--exclude-standard").stdout.splitlines():
        bad += find_private(p, p, words)
        if os.path.isfile(f"{ROOT}/{p}"):
            with open(f"{ROOT}/{p}", "rb") as f:
                raw = f.read()
            if b"\0" in raw:
                print(f"NOTE: {p} is a picture or other binary file. Look at it yourself")
            else:
                bad += find_private(p, raw.decode("utf-8", "replace"), words)
    if git("rev-parse", "HEAD").returncode == 0:
        log = git("log", "--all", "-p", "--format=%an %ae %cn %ce%n%B").stdout
        bad += find_private("commit history", log, words)
        bad += find_private("branch and tag names", git("for-each-ref", "--format=%(refname) %(contents)").stdout, words)

    for b in dict.fromkeys(bad):
        print("PROBLEM", b)
    if not words:
        print("NOTE: no private word list given, so customer names were not checked")
    print("STOP" if bad else f"OK: {len(listed)} skill(s) checked")
    return bool(bad)

if __name__ == "__main__":
    sys.exit(main())
