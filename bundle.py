# build-time bundler: fold the runtime modules into one compact file (bundle.dat),
# so the repo stays small and the plain files are rebuilt at container start.
# Format: gzip -> standard base64, wrapped in short 76-character lines (whitespace-safe).
# To edit later: run hydrate.py (writes the files out), edit them, then run this again.
# Run: python bundle.py
import base64, gzip, json, os, sys
FILES = ["runtime.json", "anchor.json", "runtime_build.py", "route_sync.py", "watchdog.py", "boot.sh", "nginx.tpl"]
SRC = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BUNDLE_SRC", ".")
blob = {f: open(os.path.join(SRC, f), "rb").read().decode("utf-8") for f in FILES}
raw = json.dumps(blob, ensure_ascii=False).encode("utf-8")
enc = base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode("ascii")
wrapped = "\n".join(enc[i:i + 76] for i in range(0, len(enc), 76)) + "\n"
open(os.path.join(SRC, "bundle.dat"), "w").write(wrapped)
print("bundled", FILES, "->", os.path.join(SRC, "bundle.dat"))
