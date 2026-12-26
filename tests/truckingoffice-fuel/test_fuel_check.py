"""python3 tests/truckingoffice-fuel/test_fuel_check.py   (made-up rows only; fake_import stands in for TruckingOffice)"""
import contextlib, csv, io, json, os, shutil, sys, tempfile, unittest
R = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "plugins", "truckingoffice-fuel", "skills")
sys.path.insert(0, os.path.join(R, "truckingoffice-fuel-update", "scripts"))
import fuel_check as F

def rd(p):
    with open(p, newline="") as fh: return list(csv.DictReader(fh))
def wr(p, d, cols=None):
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols or list(d[0])); w.writeheader(); w.writerows(d)

class T(unittest.TestCase):
    def setUp(s):
        s.t = tempfile.mkdtemp(); s.d = s.t + "/in"; s.o = s.t + "/out"
        shutil.copytree(R + "/truckingoffice-fuel-update/practice", s.d)
    def tearDown(s): shutil.rmtree(s.t)
    def go(s, *a):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): c = F.main([*a, "--out", s.o])
        return c, b.getvalue()
    def rules(s, **k):
        p = s.d + "/rules.json"; j = F.load(p); j.update(k); F.save(p, j)
    def buy(s, which, sync=True, **k):
        p = s.d + "/purchases.csv"; d = rd(p)
        [x for x in d if x["ref"] == which][0].update(k); wr(p, d)
        if sync: s.sync()
    def sync(s):
        d = rd(s.d + "/purchases.csv"); t = 0
        for x in d:
            a = x["amount"]; v = F.num(a.lstrip("-"), 2)
            t += 0 if v is None else -v if a.startswith("-") else v
        s.rules(source_rows=len(d), source_total=str(t))
    def table(s, name, f):
        p = s.d + "/" + name; d = rd(p); c = list(d[0]); wr(p, f(d), c)
    def why(s, ref):
        c, o = s.go("propose", "--dir", s.d); s.assertEqual(c, 0, o)
        return next((h["reason"] for h in rd(s.o + "/held.csv") if h["ref"] == ref), None)
    def fake_import(s, trip=""):
        out = []
        for x in rd(s.o + "/truckingoffice_import.csv"):
            out.append(dict(ref=x["description"].split(" ref ")[1], date=x["date"], truck=x["truck_number"], state=x["state"], gallons=x["gallons"],
                            amount=x["amount"], settlement="No", deduct_amount="none", trip=trip or "none"))
        return out
    def seen(s, d): wr(s.t + "/seen.csv", d, F.SEEN.split()); return s.t + "/seen.csv"
    def edit(s, d):
        for e in rd(s.o + "/edits_needed.csv"):
            k = {"company expense": "amount", "settlement": "settlement", "driver deduction": "deduct_amount", "trip": "trip"}[e["field"]]
            next(x for x in d if x["ref"] == e["ref"])[k] = e["change_to"]
        return d
    def ready(s, ok="1,3,4"):
        s.assertEqual(s.go("propose", "--dir", s.d)[0], 0)
        c, o = s.go("approve", "--ok", ok); s.assertEqual(c, 0, o)

    def test_answer_key(s):
        c, o = s.go("propose", "--dir", s.d); r = json.loads(o)
        s.assertEqual((c, r["purchases_in_file"], r["listed"], r["held"]), (0, 17, 6, 11))
        s.assertEqual((r["listed_total"], r["held_total_readable"], r["held_amounts_not_readable"]), ("2419.55", "1852.50", 1))
        s.assertEqual(r["charge_to"], {"Driver A": "1039.55", "Driver B": "1020.00", "Company": "360.00"})
        s.assertEqual([(x["ref"], x["trip"]) for x in rd(s.o + "/proposed.csv")],
                      [("M101", "T1"), ("M102", "T1"), ("M103", "T3"), ("M104", "T4"), ("M105", "T1"), ("M116", "T1")])
        s.assertEqual([h["ref"] for h in rd(s.o + "/held.csv")], ["M105"] + ["M%d" % n for n in range(106, 116)])
    def test_full_path(s):
        s.ready(); d = s.fake_import()
        s.assertEqual([x["ref"] for x in d], ["M101", "M103", "M104"])
        c, o = s.go("imported", "--seen", s.seen(d)); s.assertEqual(c, 0, o)
        s.assertEqual(len(rd(s.o + "/edits_needed.csv")), 4 + 4 + 1)
        s.assertEqual(s.go("final", "--seen", s.seen(d))[0], 2)
        d = s.edit(d); c, o = s.go("final", "--seen", s.seen(d)); s.assertEqual(c, 0, o)
        s.assertEqual({x["checked"] for x in rd(s.o + "/record.csv")}, {"yes"})
        # stopping part way and starting again asks only for what is left
        d[0]["trip"] = "none"; s.assertEqual(s.go("imported", "--seen", s.seen(d))[0], 0)
        s.assertEqual([(e["ref"], e["field"]) for e in rd(s.o + "/edits_needed.csv")], [("M101", "trip")])
    def test_import_headings(s):
        s.ready(); s.assertEqual(list(rd(s.o + "/truckingoffice_import.csv")[0]), "date amount description truck_number gallons odometer state".split())
    def test_approval(s):
        s.go("propose", "--dir", s.d)
        for bad in ("yes", "", "0", "7", "3-1", "1;2", "1-4", "all", "1 2"):
            try: c = s.go("approve", "--ok", bad)[0]
            except SystemExit as e: c = e.code
            s.assertEqual(c, 2, bad); s.assertFalse(os.path.exists(s.o + "/truckingoffice_import.csv"))
        s.assertEqual(s.go("approve", "--ok", "2")[0], 0)
        s.assertEqual(s.go("approve", "--ok", "2")[0], 2)
        s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_list_only(s):
        s.rules(mode="list_only"); s.go("propose", "--dir", s.d); s.assertEqual(s.go("approve", "--ok", "1")[0], 2)
    def test_full_mode(s):
        s.rules(mode="full"); s.ready("1-2,3,4-6"); s.assertEqual(len(rd(s.o + "/truckingoffice_import.csv")), 6)
    def warned(s):
        c, o = s.go("propose", "--dir", s.d); s.assertEqual(c, 0, o); return {x["ref"]: x["warning"] for x in rd(s.o + "/proposed.csv") if x["warning"]}
    def keep(s, *refs): s.table("purchases.csv", lambda d: [x for x in d if x["ref"] in refs]); s.sync()
    def test_price_warning_in_practice(s):
        s.assertEqual(s.warned(), {"M103": "CHECK PRICE: $8.50 a gallon. The middle Diesel price in this batch is $4.00"})
    def test_price_warning_needs_its_own_ok(s):
        s.rules(mode="full"); s.go("propose", "--dir", s.d)
        for bad in ("all", "1-6", "3-3", "1,2-4"):
            s.assertEqual(s.go("approve", "--ok", bad)[0], 2, bad); s.assertFalse(os.path.exists(s.o + "/truckingoffice_import.csv"))
        s.assertEqual(s.go("approve", "--ok", "1-6, 3")[0], 0)
    def test_all_still_works_without_warnings(s):
        s.rules(mode="full"); s.buy("M103", amount="480.00"); s.ready("all")
    def test_price_too_low(s): s.buy("M101", amount="200.00"); s.assertIn("M101", s.warned())
    def test_price_near_is_quiet(s): s.buy("M101", amount="515.00"); s.assertNotIn("M101", s.warned())
    def test_price_two_purchases(s):
        s.keep("M101", "M103"); w = s.warned(); s.assertEqual(set(w), {"M101", "M103"}); s.assertIn("only other Diesel price in this batch is $4.00", w["M103"])
        s.assertIn("is $8.50", w["M101"])
    def test_price_three_purchases(s): s.keep("M101", "M103", "M104"); s.assertEqual(set(s.warned()), {"M103"})
    def test_price_one_purchase(s):
        s.keep("M103"); s.assertEqual(s.warned(), {}); s.assertIn("Price not compared, no other Diesel", rd(s.o + "/proposed.csv")[0]["notes"])
    def test_def_not_compared_with_diesel(s):
        s.table("purchases.csv", lambda d: [dict(x, amount="45.00") if x["ref"] == "M105" else x for x in d]); s.sync()
        s.assertNotIn("M105", s.warned()); s.assertIn("no other DEF", [x for x in rd(s.o + "/proposed.csv") if x["ref"] == "M105"][0]["notes"])
    def test_repeats_do_not_move_the_middle(s):
        s.table("purchases.csv", lambda d: [x for x in d if x["ref"] in ("M101", "M103", "M104")] + [d[2]] * 4); s.sync(); s.assertEqual(set(s.warned()), {"M103"})
    def test_changed_after_list(s):
        s.go("propose", "--dir", s.d); s.buy("M101", amount="401.00"); s.assertEqual(s.go("approve", "--ok", "1")[0], 2)
    def test_copy_mistakes(s):
        s.buy("M101", sync=False, amount="410.00"); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_lost_row(s):
        s.table("purchases.csv", lambda d: d[1:]); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_rules_bad(s):
        for k in (dict(mode="go"), dict(small_limit=True), dict(small_limit=0), dict(new_from=""), dict(fuel_products=[]), dict(source_rows=None), dict(source_total="x"), dict(source_total=5), dict(new_from="01/11/2027")):
            shutil.copy(R + "/truckingoffice-fuel-update/practice/rules.json", s.d); s.rules(**k); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2, k)
    def test_missing_files(s):
        for f in ("purchases.csv", "trucks.csv", "trips.csv", "already_in_truckingoffice.csv"):
            os.rename(s.d + "/" + f, s.d + "/x"); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2, f); os.rename(s.d + "/x", s.d + "/" + f)
    def test_no_locations(s):
        os.remove(s.d + "/samsara_stops.csv"); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)  # never silently skipped
        s.rules(location_source="none"); s.go("propose", "--dir", s.d)
        s.assertTrue(all("Location not checked" in x["notes"] for x in rd(s.o + "/proposed.csv")))
    def test_bad_numbers(s):
        for g in ("abc", "nan", "1e3", "-5", "0", "1,00", "１００", "1.2345", " "):
            s.buy("M101", gallons=g); s.assertIsNotNone(s.why("M101"), g)
        s.buy("M101", gallons="100")
        for a in ("", "$", "(400.00)", "4.001", "inf", "0.00"):
            s.buy("M101", amount=a, sync=False)
            t = "3792.05" if a != "(400.00)" else "3392.05"
            s.rules(source_total=t)
            if a == "4.001": continue
            s.assertIsNotNone(s.why("M101"), a)
    def test_bad_dates(s):
        for d in ("", "01/32/2027", "1/4/27", "2027-02-30", "01/04/2027 25:99", "Jan 4"):
            s.buy("M101", date=d); s.assertEqual(s.why("M101"), "Date can't be read", d)
    def test_card_number(s):
        s.buy("M101", ref="4111 1111-1111 1111"); s.go("propose", "--dir", s.d)
        for f in ("held.csv", "proposed.csv", "proposal.json"): s.assertNotIn("4111", open(s.o + "/" + f).read())
    def test_same_ref_different(s):
        s.buy("M116", ref="M101"); s.go("propose", "--dir", s.d)
        s.assertEqual(sum(h["ref"] == "M101" for h in rd(s.o + "/held.csv")), 2)
    def test_same_buy_new_ref(s):
        def f(d): return d + [dict(d[0], ref="M999")]
        s.table("purchases.csv", f); s.sync(); s.assertIn("another row", s.why("M999"))
    def test_already_in(s):
        def add(**k): s.table("already_in_truckingoffice.csv", lambda d: [dict(date=k.get("date", "01/04/2027"), truck="901", gallons=k.get("g", "100"), amount=k.get("a", "400"), description=k.get("t", ""))])
        for k, held in ((dict(), 1), (dict(a="0.00"), 1), (dict(a=""), 1), (dict(date="01/06/2027"), 1), (dict(date="01/09/2027"), 0), (dict(g="9", t="x ref M101"), 1), (dict(g="9", t="ref M1011"), 0)):
            add(**k); s.assertEqual(s.why("M101") is not None, bool(held), k)
        add(date="bad"); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_truck_text(s):
        for t in ("", "0901", "901 "): s.buy("M101", truck=t); s.assertEqual(s.why("M101") is None, t == "901 ", repr(t))
    def test_price(s): s.buy("M101", gallons="10"); s.assertIn("Price", s.why("M101"))
    def test_driver_differs(s): s.buy("M101", driver="Driver B"); s.assertIn("Driver", s.why("M101"))
    def test_state(s):
        s.buy("M101", state=""); s.assertIn("State", s.why("M101")); s.buy("M101", state="WQ"); s.assertIn("State", s.why("M101"))
    def test_truck_elsewhere(s): s.buy("M101", city="Elko", state="NV"); s.assertIn("not in NV", s.why("M101"))
    def test_trip_problems(s):
        def one(**k): return lambda d: [dict(d[0], **k)] + d[1:]
        for k in (dict(start_date="x"), dict(end_date="x"), dict(end_date="01/01/2027"), dict(settled=""), dict(settled="maybe"), dict(trip=""), dict(trip="T2"), dict(driver="")):
            shutil.copy(R + "/truckingoffice-fuel-update/practice/trips.csv", s.d); s.table("trips.csv", one(**k)); s.assertIsNotNone(s.why("M101"), k)
    def test_open_trip(s):
        s.table("trips.csv", lambda d: [dict(d[0], end_date="")] + d[1:]); s.go("propose", "--dir", s.d)
        s.assertIn("no end date", rd(s.o + "/proposed.csv")[0]["notes"])
    def test_formula_text(s):
        s.buy("M101", vendor="=HYPERLINK(1)"); s.go("propose", "--dir", s.d); s.go("approve", "--ok", "1")
        s.assertFalse(rd(s.o + "/truckingoffice_import.csv")[0]["description"].startswith("="))
    def test_formula_ref(s): s.buy("M101", ref="=1+1"); s.assertIsNotNone(s.why("=1+1"))
    def test_headings(s):
        p = s.d + "/purchases.csv"; t = open(p).read(); open(p, "w").write(t.replace("odometer", "odo", 1)); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_import_went_wrong(s):
        s.ready()
        for i, k in enumerate((dict(truck="902"), dict(gallons="99"), dict(state="ID"), dict(date="01/05/2027"), dict(amount="0.01"), dict(trip="T9"), dict(settlement="Reimburse Driver"), dict(deduct_amount="5.00"), dict(trip=""), dict(amount=""))):
            d = s.fake_import(); s.go("imported", "--seen", s.seen(d)); d[0].update(k)
            s.assertEqual(s.go("imported", "--seen", s.seen(d))[0], 2, k); s.assertFalse(os.path.exists(s.o + "/edits_needed.csv"))
    def test_missing_double_extra(s):
        s.ready(); d = s.fake_import()
        for x in (d[1:], d + d[:1], d + [dict(d[0], ref="M777")]): s.assertEqual(s.go("imported", "--seen", s.seen(x))[0], 2)
    def test_final_wrong(s):
        s.ready(); g = s.fake_import(); s.go("imported", "--seen", s.seen(g)); g = s.edit(g)
        for k in (dict(amount="400.00"), dict(deduct_amount="40.00"), dict(deduct_amount="none"), dict(settlement="Reimburse Driver"), dict(trip="T2"), dict(deduct_amount="")):
            d = [dict(x) for x in g]; d[0].update(k); s.assertEqual(s.go("final", "--seen", s.seen(d))[0], 2, k)
    def test_trip_picked_by_import(s):
        s.ready("1"); c, _ = s.go("imported", "--seen", s.seen(s.fake_import("T1"))); s.assertEqual(c, 0)
        s.assertNotIn("trip", [e["field"] for e in rd(s.o + "/edits_needed.csv")])

    def stops(s, f): s.table("samsara_stops.csv", f)
    def test_file_source_same_answer(s):
        s.go("propose", "--dir", s.d); a = rd(s.o + "/held.csv"), [x["ref"] for x in rd(s.o + "/proposed.csv")]
        shutil.copy(os.path.dirname(os.path.abspath(__file__)) + "/locations_file_source.csv", s.d + "/locations.csv"); s.rules(location_source="file"); s.go("propose", "--dir", s.d)
        s.assertEqual(a, (rd(s.o + "/held.csv"), [x["ref"] for x in rd(s.o + "/proposed.csv")]))
    def test_source_must_be_said(s):
        for v in ("", None, "yes"): s.rules(location_source=v); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_truck_silent(s):
        s.stops(lambda d: [x for x in d if x["vehicle"] != "Unit 903"]); s.assertEqual(s.why("M104"), "No location for this truck that day")
        s.assertIn('"903"', s.go("propose", "--dir", s.d)[1])
    def test_stop_without_place(s):
        s.stops(lambda d: [dict(x, city="") if x["vehicle"] == "Unit 903" else x for x in d]); s.assertIn("No location", s.why("M104"))
    def test_unmatched_name(s):
        s.table("trucks.csv", lambda d: [dict(x, samsara_name="") if x["truck"] == "901" else x for x in d])
        s.assertIn("not matched yet, Samsara calls it Unit 901", s.why("M101"))
    def test_two_trucks_one_name(s):
        s.table("trucks.csv", lambda d: [dict(x, samsara_name="Unit 1") for x in d]); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_times_not_local(s):
        for v in ("2027-01-04T17:10:00Z", "2027-01-04T17:10:00+00:00"):
            s.stops(lambda d: [dict(d[0], arrived_local=v, left_local=v)] + d[1:]); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2, v)
    def test_bad_stop(s):
        for k in (dict(arrived_local=""), dict(vehicle=""), dict(left_local="soon"), dict(left_local="2027-01-01 01:00")):
            shutil.copy(R + "/truckingoffice-fuel-update/practice/samsara_stops.csv", s.d); s.stops(lambda d: [dict(d[0], **k)] + d[1:]); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2, k)
    def test_still_parked(s):
        s.stops(lambda d: [dict(x, left_local="") if x["vehicle"] == "Unit 903" else x for x in d]); s.buy("M104", date="01/07/2027"); s.assertIsNone(s.why("M104"))
    def confirm(s, **k): wr(s.d + "/confirmed.csv", [dict(dict(ref="M107", truck="902", confirmed_by="Driver B"), **k)])
    def test_driver_says_no_switch(s):
        s.confirm(); s.assertIsNone(s.why("M107")); s.assertIn("Truck confirmed by Driver B", open(s.o + "/proposed.csv").read())
    def test_driver_says_switch(s):
        s.confirm(truck="901"); s.assertIn("Confirmed for truck 901", s.why("M107"))
        s.buy("M107", truck="901", driver="Driver A"); s.assertIsNone(s.why("M107"))
        s.assertEqual([x["driver"] for x in rd(s.o + "/proposed.csv") if x["ref"] == "M107"], ["Driver A"])
    def test_confirm_needs_name(s): s.confirm(confirmed_by=""); s.assertEqual(s.go("propose", "--dir", s.d)[0], 2)
    def test_confirm_fixes_location_only(s):
        s.confirm(ref="M114", truck="905"); s.assertIn("settled", s.why("M114"))

if __name__ == "__main__": unittest.main()
