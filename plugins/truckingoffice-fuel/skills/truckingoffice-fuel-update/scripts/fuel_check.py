"""Checks new fuel before and after it goes into TruckingOffice. Never touches TruckingOffice itself.

  propose  --dir IN --out OUT             list every proposed entry, hold the rest with a reason
  approve  --out OUT --ok "1-3,5" | all   make TruckingOffice's import file from the approved numbers only
  imported --out OUT --seen seen.csv      compare what the import created; list the edits still needed
  final    --out OUT --seen seen.csv      compare the finished entries with what was approved

seen.csv is typed from the TruckingOffice screen: write the word none where the screen shows nothing.

IN holds rules.json, purchases.csv, trucks.csv, trips.csv and already_in_truckingoffice.csv
  location_source samsara: also samsara_stops.csv    location_source file: also locations.csv
  confirmed.csv (optional): purchases where a person confirmed the truck although the location check held them
Exit code 0 = go on, 2 = stop and show the person.
"""
import argparse, collections, csv, datetime as dt, hashlib, json, os, re, statistics, sys
from decimal import Decimal

NEED = {"purchases.csv": "ref date truck driver vendor city state product gallons amount odometer",
        "trucks.csv": "truck fuel_paid_by samsara_name",
        "trips.csv": "trip truck driver start_date end_date settled",
        "already_in_truckingoffice.csv": "date truck gallons amount description",
        "locations.csv": "date truck city state",
        "samsara_stops.csv": "vehicle arrived_local left_local city state",
        "confirmed.csv": "ref truck confirmed_by"}
SEEN = "ref date truck state gallons amount settlement deduct_amount trip"
IMPORT = ["date", "amount", "description", "truck_number", "gallons", "odometer", "state"]
DEDUCT, NO = "Deduct from Driver Pay", "No"
STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC AB BC MB NB NL NS ON PE QC SK".split())
PRICE_GAP = Decimal("0.30")  # our starting number: how far from the batch's middle price gets a warning
LONG = re.compile(r"\d(?:[ -]?\d){11,}")

class Stop(Exception):
    pass

def num(s, places):
    s = s.strip()
    if not re.fullmatch(r"\$?([0-9]{1,3}(,[0-9]{3})+|[0-9]+)(\.[0-9]{1,%d})?" % places, s):
        return None
    return Decimal(s.replace("$", "").replace(",", ""))

def num_signed(s):
    v = num(s.strip().lstrip("-"), 2)
    return -v if v is not None and s.strip().startswith("-") else v

def day(s):
    for f, p in (("%m/%d/%Y", r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}"), ("%Y-%m-%d", r"[0-9]{4}-[0-9]{2}-[0-9]{2}")):
        if re.fullmatch(p, s.strip()):
            try:
                return dt.datetime.strptime(s.strip(), f).date()
            except ValueError:
                return None
    return None

def same(s):
    return " ".join(s.split()).casefold()

def mask(s):
    return LONG.sub("(long number hidden)", s)

def rows(path, need):
    if not os.path.exists(path):
        raise Stop("Missing file: " + os.path.basename(path))
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            rd = csv.reader(fh, strict=True)
            head = [h.strip() for h in next(rd, [])]
            body = [r for r in rd if any(c.strip() for c in r)]
    except (csv.Error, UnicodeDecodeError) as ex:
        raise Stop("%s can't be read: %s" % (os.path.basename(path), ex))
    if sorted(head) != sorted(need.split()):
        raise Stop("%s needs exactly these headings: %s" % (os.path.basename(path), need))
    for n, r in enumerate(body, 1):
        if len(r) != len(head):
            raise Stop("%s, row %d has %d columns, not %d" % (os.path.basename(path), n, len(r), len(head)))
    return [dict(zip(head, (c.strip() for c in r))) for r in body]

def write(path, cols, data):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader(); w.writerows(data)

def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)

def save(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)

def digest(folder):
    d = {}
    for f in sorted(["rules.json", *NEED]):
        if os.path.exists(os.path.join(folder, f)):
            with open(os.path.join(folder, f), "rb") as fh:
                d[f] = hashlib.sha256(fh.read()).hexdigest()
    return d

def get_rules(folder):
    try:
        r = load(os.path.join(folder, "rules.json"))
        a, b = day(r["new_from"]), day(r["through"])
        ok = a and b and a <= b and r["mode"] in ("list_only", "small", "full") and type(r["small_limit"]) is int and r["small_limit"] > 0 \
            and type(r["source_rows"]) is int and num_signed(r["source_total"]) is not None \
            and r["location_source"] in ("samsara", "file", "none") and isinstance(r["fuel_products"], list) and r["fuel_products"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        ok = False
    if not ok:
        raise Stop("rules.json needs new_from, through, mode (list_only, small or full), small_limit, fuel_products, source_rows, source_total and location_source (samsara, file or none)")
    return r, a, b

def locations(folder, source, trucks, first, last):
    """Returns {day: {(truck, city, state)}} and the trucks Samsara gave nothing for."""
    where = collections.defaultdict(set)
    if source == "none":
        return where, []
    if source == "file":
        for l in rows(os.path.join(folder, "locations.csv"), NEED["locations.csv"]):
            if not day(l["date"]) or not l["truck"] or not l["city"] or l["state"].upper() not in STATES:
                raise Stop("locations.csv has a row that can't be read")
            where[day(l["date"])].add((l["truck"], same(l["city"]), l["state"].upper()))
        return where, []
    names = collections.defaultdict(list)
    for t in trucks:
        if t["samsara_name"]: names[same(t["samsara_name"])].append(t["truck"])
    if any(len(v) > 1 for v in names.values()):
        raise Stop("Two trucks have the same Samsara name in trucks.csv")
    seen = set()
    for l in rows(os.path.join(folder, "samsara_stops.csv"), NEED["samsara_stops.csv"]):
        a, b = day(l["arrived_local"][:10]), day(l["left_local"][:10]) if l["left_local"] else last
        if any(re.search(r"(Z|[+-][0-9]{2}:?[0-9]{2})$", l[c][10:]) for c in ("arrived_local", "left_local")):
            raise Stop("samsara_stops.csv has times that aren't local. Convert them to local time first")
        if not l["vehicle"] or not a or not b or b < a and l["left_local"]:
            raise Stop("samsara_stops.csv has a row that can't be read")
        truck = names.get(same(l["vehicle"]), ["not matched yet, Samsara calls it %s" % l["vehicle"]])[0]
        seen.add(truck)
        if not l["city"] or l["state"].upper() not in STATES:
            continue  # a stop Samsara couldn't name proves nothing either way
        d = max(a, first)
        while d <= min(b, last):
            where[d].add((truck, same(l["city"]), l["state"].upper())); d += dt.timedelta(days=1)
    return where, sorted(t["truck"] for t in trucks if t["truck"] not in seen)

def propose(folder, out):
    rules, first, last = get_rules(folder)
    buy = rows(os.path.join(folder, "purchases.csv"), NEED["purchases.csv"])
    trucks = rows(os.path.join(folder, "trucks.csv"), NEED["trucks.csv"])
    trips = rows(os.path.join(folder, "trips.csv"), NEED["trips.csv"])
    old = rows(os.path.join(folder, "already_in_truckingoffice.csv"), NEED["already_in_truckingoffice.csv"])
    if not buy:
        raise Stop("purchases.csv has no purchases")
    # counted separately from the original fuel file, so a row lost or changed while copying is caught here
    signed = [(-1 if re.match(r"\s*(-|\()", p["amount"]) else 1, num(re.sub(r"^\s*[-(]|\)\s*$", "", p["amount"]), 2)) for p in buy]
    total = sum((k * v for k, v in signed if v is not None), Decimal(0))
    if len(buy) != rules["source_rows"] or total != num_signed(rules["source_total"]):
        raise Stop("The copied purchases don't match the original file: %d rows and $%s copied, %s rows and $%s in the original" % (len(buy), total, rules["source_rows"], rules["source_total"]))
    for o in old:
        o["key"] = (day(o["date"]), o["truck"], num(o["gallons"], 3), num(o["amount"], 2))
        if None in (o["key"][0], o["key"][2]):  # amount may be blank there, gallons and date may not
            raise Stop("already_in_truckingoffice.csv has an unreadable date or gallons, so repeats can't be ruled out")
    where, blind = locations(folder, rules["location_source"], trucks, first, last)
    cp = os.path.join(folder, "confirmed.csv")
    sure = {}
    for c in rows(cp, NEED["confirmed.csv"]) if os.path.exists(cp) else []:
        if not all(c.values()) or same(c["ref"]) in sure:
            raise Stop("confirmed.csv needs a reference, truck and name on every row, once per purchase")
        sure[same(c["ref"])] = c
    products = {same(p) for p in rules["fuel_products"]}
    # each product's prices in this batch, one per reference, held purchases included: more prices make a better comparison
    prices = collections.defaultdict(dict)
    for p in buy:
        g, a = num(p["gallons"], 3), num(p["amount"], 2)
        if g and a: prices[same(p["product"])][same(p["ref"])] = a / g
    byref = collections.defaultdict(list)
    for p in buy:
        byref[same(p["ref"])].append(p)
    seen_ref, seen_key, listed, held = set(), set(), [], []

    def check(p):
        """Returns (reason, None) to hold, or (None, entry)."""
        ref = p["ref"]
        if not ref: return "No reference number", None
        if any(LONG.search(p[c]) for c in ("ref", "vendor", "driver")): return "Contains a long number that could be a card number", None
        if not re.fullmatch(r"\w[\w .#/-]*", ref): return "Reference has unexpected characters", None
        copies = byref[same(ref)]
        if len({tuple(c.values()) for c in copies}) > 1: return "Same reference, different details: every copy is held", None
        if same(ref) in seen_ref: return "Repeat of an earlier row in this file", None
        seen_ref.add(same(ref))
        d, g, a = day(p["date"]), num(p["gallons"], 3), num(p["amount"], 2)
        if not d: return "Date can't be read", None
        if g is None or a is None: return "Gallons or amount is blank, negative or can't be read", None
        if g == 0 or a == 0: return "Gallons or amount is zero", None
        if d < first: return "Before the start date for new fuel", None
        if d > last: return "After the end date of this batch", None
        if same(p["product"]) not in products: return "Not on the list of fuel products: " + (p["product"] or "blank"), None
        if p["state"].upper() not in STATES: return "State is blank or not recognized", None
        key = (d, p["truck"], g, a)
        if key in seen_key: return "Same truck, date, gallons and amount as another row, different reference", None
        seen_key.add(key)
        for o in old:
            if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(ref), o["description"], re.I): return "This reference is already in TruckingOffice", None
            # a few days apart still counts: card files may show the posting date. A driver-paid entry shows 0 as its amount
            if o["truck"] == p["truck"] and abs((o["key"][0] - d).days) <= 3 and o["key"][2] == g and (o["key"][3] in (None, a) or o["key"][3] == 0): return "Looks like it is already in TruckingOffice", None
        if not Decimal("1.5") <= a / g <= 10: return "Price per gallon is $%.2f, please check" % (a / g), None
        t = [x for x in trucks if x["truck"] == p["truck"]]
        if len(t) != 1: return "Truck is blank, unknown or listed twice", None
        payer = same(t[0]["fuel_paid_by"])
        if payer not in ("driver", "company"): return "Not known who pays for this truck's fuel", None
        each, seen_prices = a / g, list(prices[same(p["product"])].values())
        middle, warning = statistics.median(seen_prices), ""
        if abs(each - middle) > middle * PRICE_GAP:
            warning = "CHECK PRICE: $%.2f a gallon. " % each + (
                "The only other %s price in this batch is $%.2f" % (p["product"], 2 * middle - each) if len(seen_prices) == 2
                else "The middle %s price in this batch is $%.2f" % (p["product"], middle))
        notes, spot = [], (same(p["city"]), p["state"].upper())
        mine = {x[1:] for x in where[d] if x[0] == p["truck"]}
        others = sorted({x[0] for x in where[d] if x[0] != p["truck"] and x[1:] == spot})
        later = None  # reported only if nothing else holds the purchase
        ok_by = sure.get(same(ref))
        if ok_by and ok_by["truck"] != p["truck"]: return "Confirmed for truck %s, but the purchase says %s" % (ok_by["truck"], p["truck"]), None
        if ok_by: notes.append("Truck confirmed by " + mask(ok_by["confirmed_by"]))
        elif rules["location_source"] == "none": notes.append("Location not checked")
        elif not p["city"]: later = "No city on the purchase, so the location can't be checked"
        elif spot in mine: pass
        elif others: return "Possible truck switch: truck %s was at this stop that day. Ask the driver" % " or ".join(others), None
        elif not mine: later = "No location for this truck that day"
        elif spot[1] not in {m[1] for m in mine}: later = "Truck was not in %s that day" % spot[1]
        else: notes.append("Truck was in this state, but the city isn't confirmed")
        near = []
        for x in (x for x in trips if x["truck"] == p["truck"]):
            s, e = day(x["start_date"]), day(x["end_date"])
            if not s or (x["end_date"] and (not e or e < s)): return "This truck has a trip with dates that can't be read", None
            if s <= d and (e is None or d <= e): near.append((x, e))
        if not near: return "No trip for this truck on that date", None
        if len(near) > 1: return "More than one trip fits: " + ", ".join(x["trip"] or "blank" for x, _ in near), None
        trip, end = near[0]
        if not trip["trip"] or sum(x["trip"] == trip["trip"] for x in trips) > 1: return "Trip number is blank or used twice", None
        if same(trip["settled"]) == "yes": return "That trip is already settled", None
        if same(trip["settled"]) != "no": return "Not known whether that trip is settled", None
        if p["driver"] and trip["driver"] and same(p["driver"]) != same(trip["driver"]): return "Driver on the purchase and on the trip are different", None
        if payer == "driver" and not trip["driver"]: return "Trip has no driver to charge", None
        if later: return later, None
        if end is None: notes.append("Trip has no end date yet")
        if len(seen_prices) == 1: notes.append("Price not compared, no other %s in this batch" % p["product"])
        odo = num(p["odometer"], 1)
        if odo is None or odo <= 1:
            odo = ""; notes.append("No usable odometer, left blank")
        vendor = re.sub(r"[^\w .,&'/#-]", "", p["vendor"]).lstrip("=+-@ ")
        return None, dict(ref=ref, date=d.strftime("%m/%d/%Y"), truck=p["truck"], driver=trip["driver"], state=p["state"].upper(),
                          gallons=str(g), amount="%.2f" % a, odometer=str(odo), description=("%s ref %s" % (vendor, ref)).strip(),
                          trip=trip["trip"], paid_by=payer, company_amount="0.00" if payer == "driver" else "%.2f" % a,
                          settlement=DEDUCT if payer == "driver" else NO, deduct_amount="%.2f" % a if payer == "driver" else "",
                          price_per_gallon="%.2f" % each, warning=warning, notes="; ".join(notes))
    for n, p in enumerate(buy, 1):
        why, e = check(p)
        if why: held.append(dict(row=n, ref=mask(p["ref"]), date=mask(p["date"]), truck=mask(p["truck"]), amount=mask(p["amount"]), reason=mask(why)))
        else: listed.append(dict(e, number=len(listed) + 1, row=n))
    tot = collections.defaultdict(Decimal)
    for e in listed: tot[(e["driver"] if e["paid_by"] == "driver" else "Company")] += Decimal(e["amount"])
    readable = [x for x in (num(h["amount"], 2) for h in held) if x is not None]
    s = dict(purchases_in_file=len(buy), listed=len(listed), held=len(held), listed_total="%.2f" % sum(tot.values(), Decimal(0)),
             held_total_readable="%.2f" % sum(readable, Decimal(0)), held_amounts_not_readable=len(held) - len(readable),
             charge_to={k: "%.2f" % v for k, v in sorted(tot.items())}, location_source=rules["location_source"], trucks_without_samsara_stops=blind,
             price_warnings=[e["number"] for e in listed if e["warning"]], mode=rules["mode"])
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):  # nothing from an earlier batch may be mistaken for this one
        if f in ("approved.json", "truckingoffice_import.csv", "edits_needed.csv", "record.csv"): raise Stop("OUT already holds an approved batch. Use a new folder")
    save(os.path.join(out, "proposal.json"), dict(folder=os.path.abspath(folder), files=digest(folder), rules=rules, entries=listed, held=held, summary=s))
    cols = "number warning ref date truck driver gallons price_per_gallon state trip amount".split()
    view = [dict(e, **{"company expense: import makes": e["amount"], "company expense: change to": e["company_amount"],
                       "settlement: import makes": NO, "settlement: change to": e["settlement"], "driver deduction: change to": e["deduct_amount"]}) for e in listed]
    write(os.path.join(out, "proposed.csv"), cols + ["company expense: import makes", "company expense: change to", "settlement: import makes",
          "settlement: change to", "driver deduction: change to", "notes"], view)
    write(os.path.join(out, "held.csv"), "row ref date truck amount reason".split(), held)
    return s, True

def pick(text, n):
    if same(text) == "all": return set(range(1, n + 1))
    got = set()
    for part in text.split(","):
        m = re.fullmatch(r"\s*([0-9]{1,5})\s*(?:-\s*([0-9]{1,5})\s*)?", part)
        if not m: raise Stop("Approval must be the word all, or numbers such as 1-3,5")
        a, b = int(m[1]), int(m[2] or m[1])
        if not 1 <= a <= b <= n: raise Stop("Number %s is not on the list of 1 to %d" % (part.strip(), n))
        got |= set(range(a, b + 1))
    return got

def earlier(out, name):
    try: return load(os.path.join(out, name))
    except (OSError, ValueError): raise Stop("Run the step before this one first (%s missing)" % name)

def approve(out, ok):
    p = earlier(out, "proposal.json")
    if os.path.exists(os.path.join(out, "approved.json")): raise Stop("This list was already approved once. Make a new list, so nothing is imported twice")
    if digest(p["folder"]) != p["files"]: raise Stop("A file changed after the list was made. Make the list again")
    if not p["entries"]: raise Stop("Nothing is on the list to approve")
    want, r = pick(ok, len(p["entries"])), p["rules"]
    alone = {int(x) for x in ok.split(",") if x.strip().isdigit()}
    skipped = [str(x["number"]) for x in p["entries"] if x["warning"] and x["number"] in want and x["number"] not in alone]
    if skipped: raise Stop("Number %s has a price warning. Each one needs its own OK by number, not all or a range" % ", ".join(skipped))
    if r["mode"] == "list_only": raise Stop("This run only lists. Nothing may be entered yet")
    if r["mode"] == "small" and len(want) > r["small_limit"]: raise Stop("The first entries are limited to %d purchases" % r["small_limit"])
    e = [x for x in p["entries"] if x["number"] in want]
    save(os.path.join(out, "approved.json"), e)
    write(os.path.join(out, "truckingoffice_import.csv"), IMPORT, [dict(x, truck_number=x["truck"]) for x in e])
    return dict(approved=len(e), total="%.2f" % sum(Decimal(x["amount"]) for x in e), not_approved=len(p["entries"]) - len(e)), True

def compare(out, seen, final):
    want = earlier(out, "approved.json")
    got = collections.defaultdict(list)
    for s in rows(seen, SEEN): got[same(s["ref"])].append(s)
    wrong, edits, rec = [], [], []
    for r in set(got) - {same(w["ref"]) for w in want}: wrong.append("%s: in TruckingOffice's list but not approved" % (mask(got[r][0]["ref"]) or "(blank reference)"))
    for w in want:
        g = got.get(same(w["ref"]), [])
        if len(g) != 1:
            wrong.append("%s: found %d times, expected once" % (w["ref"], len(g))); continue
        g, bad = g[0], []
        unread = [c for c in SEEN.split() if g[c] == ""]
        if unread:
            wrong.append("%s: not read from the screen: %s" % (w["ref"], ", ".join(unread))); continue
        g = {k: "" if same(v) == "none" else v for k, v in g.items()}
        if day(g["date"]) != day(w["date"]): bad.append("date")
        if g["truck"] != w["truck"]: bad.append("truck")
        if g["state"].upper() != w["state"]: bad.append("state")
        if num(g["gallons"], 3) != Decimal(w["gallons"]): bad.append("gallons")
        amt, ded = num(g["amount"] or "0", 2), num(g["deduct_amount"], 2)
        end = [("company expense", amt == Decimal(w["company_amount"]), g["amount"], w["company_amount"]),
               ("settlement", same(g["settlement"]) == same(w["settlement"]), g["settlement"], w["settlement"]),
               ("driver deduction", (ded == Decimal(w["deduct_amount"])) if w["deduct_amount"] else g["deduct_amount"] == "" or ded == 0, g["deduct_amount"], w["deduct_amount"]),
               ("trip", g["trip"] == w["trip"], g["trip"], w["trip"])]
        todo = [(f, a, b) for f, ok, a, b in end if not ok]
        if final: bad += ["%s is '%s', approved '%s'" % (f, a, b) for f, a, b in todo]
        else:  # each value must be what the person was told the import makes, or already finished
            for f, a, b in todo:
                expected = {"company expense": amt == Decimal(w["amount"]), "settlement": same(a) == same(NO), "driver deduction": a == "" or ded == 0, "trip": a == ""}[f]
                if expected: edits.append(dict(ref=w["ref"], field=f, now=a, change_to=b))
                else: bad.append("%s is '%s', not what the list said" % (f, a))
        if bad: wrong.append("%s: %s" % (w["ref"], "; ".join(bad)))
        rec.append(dict(w, checked="NO" if bad else "yes", seen=json.dumps(g)))
    if final:
        write(os.path.join(out, "record.csv"), "ref date truck driver trip gallons state amount company_amount settlement deduct_amount checked seen".split(), rec)
    else:
        path = os.path.join(out, "edits_needed.csv")
        if wrong:
            if os.path.exists(path): os.remove(path)
        else: write(path, ["ref", "field", "now", "change_to"], edits)
    return dict(approved=len(want), matched=sum(r["checked"] == "yes" for r in rec), edits_needed=0 if wrong or final else len(edits), problems=wrong), not wrong

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["propose", "approve", "imported", "final"])
    ap.add_argument("--dir"); ap.add_argument("--out", required=True); ap.add_argument("--ok"); ap.add_argument("--seen")
    a = ap.parse_args(argv)
    need = {"propose": "dir", "approve": "ok", "imported": "seen", "final": "seen"}[a.step]
    if not getattr(a, need): ap.error("%s needs --%s" % (a.step, need))
    try:
        res, ok = propose(a.dir, a.out) if a.step == "propose" else approve(a.out, a.ok) if a.step == "approve" else compare(a.out, a.seen, a.step == "final")
    except Stop as ex:
        print("STOP: %s" % ex); return 2
    print(json.dumps(res, indent=1))
    if not ok: print("STOP: show the person these problems before anything else is changed.")
    return 0 if ok else 2

if __name__ == "__main__":
    sys.exit(main())
