# runtime loader: restore the runtime modules from the bundle into /opt at container start.
# Plaintext exists only inside the running container, never in the shipped image layers or the repo.
# Format: base64 (whitespace tolerated) of "ENCS" + nonce[16] + stream(plain gzip) or plain gzip.
import base64, gzip, hashlib, json, os, sys

SRC = os.environ.get("BUNDLE_PATH", "/opt/bundle.dat")
OUT = os.environ.get("BUNDLE_OUT", "/opt")
DEFAULT_KEY = "aizen-bundle-v2"


def _key():
    k = os.environ.get("BUNDLE_KEY") or ""
    if not k:
        for p in (os.environ.get("BUNDLE_KEY_FILE", ""), "/opt/bundle.key", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bundle.key")):
            if p and os.path.exists(p):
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


data = b"".join(open(SRC, "rb").read().split()).decode("ascii")
data += "=" * (-len(data) % 4)
body = base64.b64decode(data)
if body[:4] == b"ENCS":
    raw = _xor(body[4 + 16:], _key(), body[4:20])
    raw = gzip.decompress(raw)
else:
    raw = gzip.decompress(body)
blob = json.loads(raw)
for name, text in blob.items():
    p = os.path.join(OUT, os.path.basename(name))
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, p)
    os.chmod(p, 0o600)
print("[core] restored", len(blob), "runtime files to", OUT)
