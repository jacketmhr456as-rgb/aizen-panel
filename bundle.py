# build-time bundler: fold the runtime modules into one encrypted file (bundle.dat).
# Format: base64("ENCS" + nonce[16] + stream-cipher(body)) where body = gzip(json).
# The stream cipher is SHA-256 based (no third-party deps, works anywhere).
# Key: BUNDLE_KEY env, else ./bundle.key, else the built-in default.
# Run: python3 bundle.py [src_dir]
import base64, gzip, hashlib, json, os, sys

FILES = ["runtime.json", "anchor.json", "runtime_build.py", "route_sync.py", "watchdog.py", "boot.sh", "nginx.tpl"]
SRC = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BUNDLE_SRC", ".")
DEFAULT_KEY = "aizen-bundle-v2"


def _key():
    k = os.environ.get("BUNDLE_KEY") or ""
    if not k:
        for p in (os.path.join(SRC, "bundle.key"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "bundle.key")):
            if os.path.exists(p):
                k = open(p).read().strip()
                break
    return hashlib.sha256((k or DEFAULT_KEY).encode()).digest()


def _xor(data, key, nonce):
    out = bytearray(len(data))
    for i in range(0, len(data), 32):
        ks = hashlib.sha256(key + nonce + (i // 32).to_bytes(4, "big")).digest()
        chunk = data[i:i + 32]
        for j, b in enumerate(chunk):
            out[i + j] = b ^ ks[j]
    return bytes(out)


blob = {f: open(os.path.join(SRC, f), "rb").read().decode("utf-8") for f in FILES}
raw = gzip.compress(json.dumps(blob, ensure_ascii=False).encode("utf-8"), 9, mtime=0)
nonce = os.urandom(16)
body = b"ENCS" + nonce + _xor(raw, _key(), nonce)
enc = base64.b64encode(body).decode("ascii")
wrapped = "\n".join(enc[i:i + 76] for i in range(0, len(enc), 76)) + "\n"
open(os.path.join(SRC, "bundle.dat"), "w").write(wrapped)
print("bundled", FILES, "->", os.path.join(SRC, "bundle.dat"), "(encrypted)")
