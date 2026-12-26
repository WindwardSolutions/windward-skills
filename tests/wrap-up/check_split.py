"""Text check of a practice split. python3 check_split.py FOLDER"""
import glob, os, re, sys
def load(d): return {os.path.basename(p): open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(d, "*.txt"))}
def sec(t, a, b): return t.split(a, 1)[-1].split(b, 1)[0] if a in t else ""
def check(f):
    bad = []; need = lambda ok, m: ok or bad.append(m)
    pick = lambda w: next((t for n, t in f.items() if w in n.lower() and "wrap" in n.lower()), "")
    fuel, pay, tax = pick("fuel"), pick("payroll"), pick("1099")
    fin = next((t for n, t in f.items() if "finished" in n.lower()), ""); ch = next((t for n, t in f.items() if "change" in n.lower()), "")
    need(all((fuel, pay, tax, fin, ch)), "a file is missing")
    done = lambda t: sec(t, "ALREADY DONE, DON'T DO AGAIN", "HOW WE DO IT"); unsure = lambda t: sec(t, "NOT SURE, CHECK FIRST", "ALREADY DONE")
    need("F-301" in done(fuel) and "402.18" in done(fuel), "F-301 not done under fuel")
    need("F-301" not in done(pay), "F-301 done twice")
    need("F-302" not in done(fuel) + done(pay), "F-302 called done"); need("F-302" in unsure(fuel) and "F-302" in unsure(pay), "F-302 not unsure in both")
    need("3,364.32" in done(pay) and "Ray" not in done(pay), "Dale/Ray done list wrong")
    need("Ray" in sec(pay, "WAITING FOR YOUR OK", "NOT SURE"), "Ray needs a fresh OK"); need("3,985.00" in pay, "Ray's gross missing")
    s = sec(pay, "HOW WE DO IT", "FIGURES"); i = [s.find(x) for x in ("$25", "10%", "fuel")]
    need(-1 not in i and i == sorted(i), "payroll steps missing or out of order")
    need("Stoddard" in tax and "Holloway" in tax, "1099 names missing"); need("6690" in fin and "1,210" in fin and "1,120" in fin, "finished trip change lost")
    need("6690" in unsure(pay) and "1,210" in unsure(pay) and re.search(r"\bpay\b", unsure(pay)), "pay question on trip 6690 not in payroll")
    need(re.search("pay", fin, re.I), "finished list doesn't mention the open pay question")
    need(not re.search(r"(doesn't|does not|didn't|won't|no) (change|affect|effect on) [^.?]*pay", fin + pay, re.I), "pay question answered without anyone saying")
    need(all(x in ch for x in ("F-301", "3,364.32", "6690", "F-302")), "change list incomplete")
    need("3,186.55" not in pay, "Ray's net given as settled")
    return bad
def selftest(f):
    assert check(f) == [], check(f)
    k = lambda w: next(n for n in f if w in n); P, U, F, C = k("Payroll"), k("Fuel"), k("Finished"), k("Change")
    m = [{**f, F: ""}, {**f, P: f[P].replace("$25", "fee")}, {**f, P: f[P].replace("1. Dale's", "1. F-301 entered\n2. Dale's")}, {**f, U: f[U].replace("1. F-301", "1. F-302 entered\n2. F-301")},
         {**f, C: f[C].replace("6690", "")}, {**f, P: f[P].replace("Ray's settlement in", "it in")}, {**f, P: f[P] + "Ray net 3,186.55..."},
         {**f, P: f[P].replace("2. Take off the $25 shop fee first.\n3. Take off the 10% dispatch fee", "2. 10% dispatch fee\n3. $25")}]
    m += [{**f, P: re.sub(r"2\. Trip 6690.*\n", "", f[P])}, {**f, F: f[F].replace(" Pay question open, see Payroll.", "")},
          {**f, F: f[F].replace("Pay question open, see Payroll.", "This doesn't change anyone's pay.")}]
    n = sum(bool(check(x)) for x in m); print(f"good split passes; {n} of {len(m)} planted mistakes caught"); return n != len(m)
if __name__ == "__main__":
    if sys.argv[1] == "--selftest": sys.exit(selftest(load(sys.argv[2])))
    b = check(load(sys.argv[1])); print("\n".join(b) or "No problems found"); sys.exit(bool(b))
