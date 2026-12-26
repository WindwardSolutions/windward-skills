"""Makes a zip of one plugin to try in Claude before release.  python3 tools/make_zip.py PLUGIN"""
import json, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
src = f"{ROOT}/plugins/{name}"
with open(f"{src}/.claude-plugin/plugin.json") as f:
    version = json.load(f)["version"]
os.makedirs(f"{ROOT}/dist", exist_ok=True)
out = f"{ROOT}/dist/{name}-{version}.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for d, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            p = os.path.join(d, f)
            z.write(p, os.path.relpath(p, src))
print(out)
