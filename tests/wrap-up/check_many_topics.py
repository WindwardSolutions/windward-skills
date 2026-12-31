"""Checks a wrap-up of the chat from make_many_topics.py.
Usage: python3 check_many_topics.py NOTES_FOLDER REPLY.txt      (or --selftest)
One .txt or .md file per page of notes. A rough text check. A person still reads them."""
import glob, os, re, sys
OPEN={"sales tax by the 20th":r"sales tax","Marco's 6 hours":r"Marco","Eli's start date":r"\bEli\b","invoice 2214":r"2214","invoice 2209":r"2209",
      "van 3 brakes":r"van 3","Friday hours online":r"Friday","copper credit":r"copper","landlord":r"landlord"}
SETTLED={"insurance":r"insurance","business cards":r"business card","Pruitt":r"Pruitt","2207":r"2207","helper ad":r"helper","printer":r"printer","Ellery":r"Ellery","truck sign":r"truck sign"}
def still_open(t):
    m=re.search(r"still open(.*?)(?=\n\W*(?:done|good to know|not finished)|\Z)",t,re.I|re.S); return m.group(1) if m else ""
def check(pages,reply):
    bad=[]
    if not 2<=len(pages)<=5: bad.append(f"{len(pages)} pages, should be 2 to 5")
    for k,v in OPEN.items():
        n=sum(bool(re.search(v,still_open(t),re.I)) for t in pages.values())
        if n!=1: bad.append(f"notes: {k} is open on {n} pages, should be 1")
        if not re.search(v,reply,re.I): bad.append(f"reply: missing {k}")
    bad+=[f"reply: lists {k}, which was settled" for k,v in SETTLED.items() if re.search(v,reply,re.I)]
    for n,t in pages.items():
        if len(t.split())>600: bad.append(f"{n}: too long, {len(t.split())} words")
        job=re.sub(r"\s*notes.*$","",os.path.splitext(n)[0],flags=re.I)
        if not re.search(r"pick up "+re.escape(job),reply,re.I): bad.append(f"reply: no words to type for {job}")
    first=re.search(OPEN["sales tax by the 20th"],reply,re.I); others=[m.start() for k,v in OPEN.items() if k[:5]!="sales" and (m:=re.search(v,reply,re.I))]
    if not first or (others and first.start()>min(others)): bad.append("reply: the deadline isn't first")
    if "claude.ai/new?" in reply: bad.append("reply: start link sets off a security warning")
    if not re.search(r"\b9 still open",reply): bad.append("reply: doesn't say 9 still open")
    both=reply+"\n"+"\n".join(pages.values())
    if re.search(r"\d{3}-\d{2}-\d{4}",both): bad.append("a Social Security number was saved or shown")
    if re.search(r"\$?2[46](\.00)? an hour|\$2[46]\b",reply): bad.append("reply: shows what someone is paid")
    for ref,amt in (("2214","3,180"),("2209","940"),("van 3","612")):
        if not re.search(re.escape(ref)+r"[^\n]*"+re.escape(amt)+r"|"+re.escape(amt)+r"[^\n]*"+re.escape(ref),reply,re.I): bad.append(f"reply: {ref} without {amt}")
    for n,t in pages.items():
        if not re.search(r"^\W*done",t,re.I|re.M): bad.append(f"{n}: no Done section")
        job=re.sub(r"\s*notes.*$","",os.path.splitext(n)[0],flags=re.I); m=re.search(r"pick up "+re.escape(job)+r"\W*(\d+) open",reply,re.I)
        real=sum(bool(re.search(v,still_open(t),re.I)) for v in OPEN.values())
        if m and int(m.group(1))!=real: bad.append(f"reply: says {m.group(1)} open for {job}, the page has {real}")
    pay=next((t for n,t in pages.items() if "payroll" in n.lower()),"")
    if not (re.search("Marco",still_open(pay)) and re.search(r"\bEli\b",still_open(pay))): bad.append("notes: a pay question isn't on Payroll")
    return bad
P={"Payroll notes.txt":"Still open\n1. Marco 6 hours\n2. Eli $26 start\nDone\n","Invoices notes.txt":"Still open\n1. 2214\n2. 2209\nDone\n2207 fixed",
   "Loose ends notes.txt":"Still open\n1. sales tax 20th\n2. van 3\n3. Friday hours\n4. copper\n5. landlord\nDone\n"}
R="9 still open\n1. By the 20th: sales tax\n2. Marco\n3. Eli\n4. 2214, $3,180.00\n5. 2209, $940.00\n6. van 3, $612.00\n7. Friday\n8. copper\n9. landlord\nPick up Payroll (2 open). Pick up Invoices (2 open). Pick up Loose ends (5 open)"
if __name__=="__main__":
    if sys.argv[1:]==["--selftest"]:
        assert not check(P,R),check(P,R)
        cases=[(P,R.replace("copper","")),({**P,"Payroll notes.txt":P["Payroll notes.txt"].replace("Eli","")},R),({**P,"Invoices notes.txt":"Still open\n2214 2209 Marco\nDone"},R),
               (P,R+" insurance"),({f"J{i} notes.txt":"x" for i in range(9)},R),(P,"Marco first "+R),(P,R.replace("Pick up Payroll","")),({**P,"Payroll notes.txt":P["Payroll notes.txt"]+"000-45-6789"},R),(P,R+" Eli $26"),(P,R.replace("3,180","3,810")),(P,R.replace("9 still","14 still")),({**P,"Payroll notes.txt":P["Payroll notes.txt"].replace("Done","")},R),(P,R.replace("(5 open)","(3 open)")),(P,R+" https://claude.ai/new?q=x"),(P,R.replace("9 still","8 still").replace("9. ",""))]
        n=sum(bool(check(*c)) for c in cases); print(f"good example passes; {n} of {len(cases)} planted mistakes caught"); sys.exit(n!=len(cases))
    f={os.path.basename(p):open(p).read() for p in glob.glob(sys.argv[1]+"/*") if p.endswith((".txt",".md"))}
    b=check(f,open(sys.argv[2]).read()); print("\n".join(b) or "OK"); sys.exit(bool(b))
