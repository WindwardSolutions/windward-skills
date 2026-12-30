"""Checks an update to saved notes: nothing finished may disappear, and no private numbers may get in.
Usage: python3 check_update.py BEFORE.txt AFTER.txt      (or --selftest)
A rough text check. A person still reads the notes."""
import re, sys
PRIVATE = [r"\b\d{3}-\d{2}-\d{4}\b", r"\b\d{2}-\d{7}\b", r"\b(?:\d[ -]?){15,16}\b", r"password\s*[:=]\s*\S+"]

def done(t):
    m = re.search(r"ALREADY DONE, DON'T DO AGAIN\n(.*?)(?=\n[A-Z][A-Z ,']{6,}\n|\Z)", t.replace("\u2019", "'"), re.S)
    return [re.sub(r"^\d+\.\s*", "", l).strip() for l in (m.group(1) if m else "").splitlines() if l.strip() and l.strip() != "None"]

def check(before, after):
    kept = done(after)
    bad = [f"finished entry gone or changed: {l[:60]}" for l in done(before) if l not in kept]
    return bad + ["private number in the notes" for p in PRIVATE if re.search(p, after, re.I)]

def selftest():
    a = "ALREADY DONE, DON'T DO AGAIN\n1. J-1 $40.10 entered\n2. J-2 $51.00 entered\n\nHOW WE DO IT\nNone\n"
    b = a.replace("\n\nHOW", "\n3. J-3 $9.00 entered\n\nHOW")
    assert check(a, b) == [], check(a, b)
    m = {"line dropped": b.replace("1. J-1 $40.10 entered\n", ""), "amount changed": b.replace("51.00", "15.00"), "all replaced": "ALREADY DONE, DON'T DO AGAIN\n1. J-3 $9.00 entered\n",
         "tax id": b + "000-12-3456", "business tax id": b + "00-1234567", "card": b + "7083 0512 3456 7890", "password": b + "password: x1"}
    miss = [k for k, v in m.items() if not check(a, v)]
    print(f"good update passes; {len(m)-len(miss)} of {len(m)} planted mistakes caught", miss or ""); return bool(miss)

if __name__ == "__main__":
    if sys.argv[1] == "--selftest": sys.exit(selftest())
    b = check(*(open(p, encoding="utf-8").read() for p in sys.argv[1:3])); print("\n".join(b) or "No problems found"); sys.exit(bool(b))
