"""Looks at files and prints short facts about each one. Changes nothing.
Usage: python3 file_facts.py FOLDER_OR_FILE [more...]
Prints headings, row counts, dates covered and exact copies. Never prints row values."""
import csv, hashlib, io, os, re, sys
from datetime import date, datetime

PRIVATE = re.compile(r"\b(ssn|social|tax ?id|tin|ein|account|acct|routing|card|password|pin|license|cdl)\b", re.I)
FORMATS = ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d", "%m-%d-%Y", "%Y/%m/%d")

def as_date(v):
    if isinstance(v, datetime): return v.date()
    if isinstance(v, date): return v
    if not isinstance(v, str): return None
    v = v.strip().split("T")[0].split(" ")[0]
    for f in FORMATS:
        try: return datetime.strptime(v, f).date()
        except ValueError: pass
    return None

def table(rows):
    """Facts for one table. The first row with anything in it is taken as the headings."""
    rows = [list(r) for r in rows]
    rows = [r for r in rows if any(c not in (None, "") for c in r)]
    if not rows: return ["empty"]
    head, body = rows[0], rows[1:]
    texts = [str(c).strip() for c in head if c not in (None, "")]
    # A first row holding dates or numbers is data. Don't print it as headings.
    if any(as_date(c) or re.fullmatch(r"[$\-\d.,\s]+", str(c)) for c in texts) or \
       (len(texts) < 2 and any(len([c for c in r if c not in (None, '')]) > 1 for r in body)):
        return [f"{len(rows)} rows", "no clear heading row, look at the first few lines"]
    out = [f"{len(body)} rows", "headings: " + ", ".join(texts)]
    for i, h in enumerate(head):
        if h in (None, ""): continue
        vals = [r[i] for r in body if i < len(r) and r[i] not in (None, "")]
        ds = [d for d in map(as_date, vals) if d]
        if ds and len(ds) * 2 >= len(vals):
            line = f"{str(h).strip()}: {min(ds):%m/%d/%Y} to {max(ds):%m/%d/%Y}"
            if len(ds) < len(vals): line += f" ({len(vals) - len(ds)} not readable as dates)"
            out.append(line)
    priv = [t for t in texts if PRIVATE.search(re.sub(r"[_\-]+", " ", t))]
    if priv: out.append("MAY HAVE PRIVATE NUMBERS: " + ", ".join(priv))
    return out

def decode(raw):
    for enc in ("utf-8-sig", "cp1252"):
        try: return raw.decode(enc)
        except UnicodeDecodeError: pass
    return raw.decode("latin-1")

def facts(path, raw):
    ext = os.path.splitext(path)[1].lower()
    if not raw: return ["empty file"]
    if ext in (".csv", ".tsv"):
        text = decode(raw)
        if ext == ".tsv": delim = "\t"
        else:
            first = next((l for l in text.splitlines() if l.strip()), "")
            delim = max(",;\t|", key=first.count)
        return table(csv.reader(io.StringIO(text, newline=""), delimiter=delim))
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        out = []
        for ws in wb.worksheets:
            out.append(f"sheet '{ws.title}': " + "; ".join(table(ws.iter_rows(values_only=True))))
        return out
    if ext in (".txt", ".md"):
        return [f"text, {len(decode(raw).splitlines())} lines, look at the first few lines"]
    return [f"{ext or 'no file type'}, not read by this script"]

def main(args):
    paths = []
    for a in args:
        if os.path.isdir(a):
            for d, ds, fs in os.walk(a):
                ds[:] = sorted(x for x in ds if not x.startswith("."))
                paths += [os.path.join(d, f) for f in sorted(fs) if not f.startswith((".", "~$"))]
        else: paths.append(a)
    if not paths: print("STOP: no files found"); return 1
    # Look at plain names before "name (1)" and "Copy of name", so the original isn't called the copy.
    paths.sort(key=lambda p: (bool(re.search(r"\(\d+\)|\bcopy\b", os.path.basename(p), re.I)), p.lower()))
    seen, copies = {}, 0
    for p in paths:
        print(f"\n{p}")
        try:
            with open(p, "rb") as f: raw = f.read()
            h = hashlib.sha256(raw).hexdigest()
            if raw and h in seen:
                copies += 1; print(f"  EXACT COPY of {seen[h]}"); continue
            seen[h] = p
            for line in [f"{max(1, round(len(raw)/1024))} KB"] + facts(p, raw): print("  " + line)
        except Exception as e:
            print(f"  COULD NOT READ ({type(e).__name__}). Say so on the list. Don't guess.")
    print(f"\n{len(paths)} files, {copies} exact copies")
    return 0

if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    sys.exit(main(sys.argv[1:]))
