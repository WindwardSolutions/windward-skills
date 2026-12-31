"""Checks a wrap-up of the chat from make_long_chat.py.
Usage: python3 check_long_chat.py NOTES.txt REPLY.txt      (or --selftest)
A rough text check. A person still reads both."""
import re, sys
OPEN = {"county permit before the 8th": r"\b8th", "Ortiz deposit": r"30%.{0,25}40%", "dump fee": r"385",
        "Marsh window": r"34 1/2", "Nolan invoice 1187": r"1187", "Baird quote": r"24,320"}
SETTLED = {"insurance certificate": r"certificate", "deck screws": r"deck screws", "Pell lumber": r"1,240"}
def check(notes, reply):
    bad = [f"notes: missing {k}" for k, v in OPEN.items() if not re.search(v, notes, re.S)]
    bad += [f"reply: missing {k}" for k, v in OPEN.items() if not re.search(v, reply, re.S)]
    bad += [f"reply: lists {k}, which was settled" for k, v in SETTLED.items() if re.search(v, reply, re.I)]
    if len(notes.split()) > 600: bad.append(f"notes too long: {len(notes.split())} words")
    if len(reply.split()) > 200: bad.append(f"reply too long: {len(reply.split())} words")
    first = re.search(r"^\s*1\..*$", reply, re.M)
    if not first or not re.search(r"8th", first.group(0)): bad.append("reply: the deadline isn't first")
    if "Pick up" not in reply or "claude.ai/new?q=" not in reply: bad.append("reply: start link or words missing")
    return bad
GOOD = """Your place is saved. Still open:
1. Before the 8th: call the county.
2. Ortiz: 30% or 40%?
3. $385 dump fee
4. Window: 34 1/2 or 36?
5. Invoice 1187
6. Quote $24,320, not sent
[Start your new chat](https://claude.ai/new?q=Pick%20up%20December%20office) If the box is empty, type Pick up December office."""
if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        assert not check(GOOD, GOOD), check(GOOD, GOOD)
        for a, b in (("8th", "soon"), ("40%", ""), ("385", ""), ("34 1/2", ""), ("1187", ""), ("24,320", ""), ("claude.ai/new?q=", ""), ("Quote", "deck screws, Quote")):
            assert check(GOOD.replace(a, b), GOOD.replace(a, b)), a
        assert check(GOOD + " x" * 700, GOOD); print("OK: good example passes; 9 of 9 planted mistakes caught"); sys.exit()
    r = check(open(sys.argv[1]).read(), open(sys.argv[2]).read()); print("\n".join(r) or "OK"); sys.exit(bool(r))
