import hashlib, os, subprocess, sys, tempfile, unittest, datetime
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "plugins", "wrap-up", "skills")
S = os.path.join(ROOT, "wrap-up/scripts/file_facts.py"); P = os.path.join(ROOT, "wrap-up/practice/organize/files")
def run(*a): return subprocess.run([sys.executable, S, *a], capture_output=True, text=True)
class T(unittest.TestCase):
    def setUp(s): s.d = tempfile.mkdtemp()
    def w(s, n, b):
        p = os.path.join(s.d, n); open(p, "wb").write(b if isinstance(b, bytes) else b.encode()); return p
    def test_practice(s):
        o = run(P).stdout
        s.assertIn("9 files, 1 exact copies", o); s.assertRegex(o, r"_copy\.csv\n  EXACT COPY of .*FuelDownload_Dec\.csv")
        s.assertIn("MAY HAVE PRIVATE NUMBERS: tax_id", o)
        for v in ("000-12", "48210", "3397", "412.30", "Dale", "Bluebird"): s.assertNotIn(v, o)
    def test_changes_nothing(s):
        f = lambda: {n: (hashlib.sha256(open(os.path.join(P, n), "rb").read()).hexdigest(), os.stat(os.path.join(P, n)).st_mtime_ns) for n in os.listdir(P)}
        a = f(); run(P); s.assertEqual(a, f())
    def test_no_headings_not_printed(s):
        s.w("a.csv", "Dale Pruitt,000-12-3456,4210.00\nRay,000-65-4321,1\n"); o = run(s.d).stdout
        s.assertIn("no clear heading", o); s.assertNotIn("Dale", o); s.assertNotIn("000-12", o)
    def test_title_row(s):
        s.w("a.csv", "Fuel report for Dale\ndate,amount\n12/01/2026,5\n"); o = run(s.d).stdout
        s.assertIn("no clear heading", o); s.assertNotIn("Dale", o)
    def test_xlsx_two_sheets(s):
        import openpyxl
        wb = openpyxl.Workbook(); w = wb.active; w.title = "Fuel"; w.append(["Date", "Card Number"]); w.append([datetime.datetime(2026, 1, 5), "7083"]); w.append([datetime.datetime(2026, 12, 9), "7083"])
        wb.create_sheet("Trips").append(["Trip", "Truck"]); wb.save(os.path.join(s.d, "y.xlsx")); o = run(s.d).stdout
        for x in ("sheet 'Fuel'", "sheet 'Trips'", "01/05/2026 to 12/09/2026", "PRIVATE NUMBERS: Card Number"): s.assertIn(x, o)
        s.assertNotIn("7083", o)
    def test_broken_file_doesnt_stop_rest(s):
        s.w("bad.xlsx", b"nope"); s.w("ok.csv", "a,b\nx,y\n"); r = run(s.d)
        s.assertEqual(r.returncode, 0); s.assertIn("COULD NOT READ", r.stdout); s.assertIn("headings: a, b", r.stdout)
    def test_odd_dates_and_encoding(s):
        s.w("a.csv", "Datum;Caf\xe9\n12/01/2026;x\nlast week;y\n".encode("cp1252")); o = run(s.d).stdout
        s.assertIn("Caf\xe9", o); s.assertIn("1 not readable as dates", o)
    def test_empty_missing_none(s):
        s.assertIn("STOP", run(s.d).stdout); s.w("e.csv", ""); s.w("f.csv", ""); o = run(s.d).stdout
        s.assertEqual(o.count("empty file"), 2); s.assertIn("COULD NOT READ", run("/nope.csv").stdout)
    def test_similar_not_called_copy(s):
        s.w("a.csv", "a,b\n1,2\n"); s.w("a (1).csv", "a,b\n1,3\n"); s.assertIn("0 exact copies", run(s.d).stdout)
    def test_original_named_first(s):
        s.w("a.csv", "a,b\nx,y\n"); s.w("a (1).csv", "a,b\nx,y\n"); s.assertRegex(run(s.d).stdout, r"a \(1\)\.csv\n  EXACT COPY of .*a\.csv")
    def test_big_year(s):
        s.w("y.csv", "load,date,rate\n" + "".join(f"{i},0{i%9+1}/11/2026,{i}\n" for i in range(4200))); o = run(s.d).stdout
        s.assertIn("4200 rows", o); s.assertLess(len(o), 400)
if __name__ == "__main__": unittest.main()
