#!/bin/bash
# AIZEN boot entry: restore the runtime bundle, then hand over to the main boot script.
set -e
if [ -f /opt/bundle.dat ]; then
  python3 /opt/hydrate.py || { echo "[core] FATAL: could not restore runtime"; exit 1; }
fi
# per-boot jitter: a small random pause so the startup moment is not perfectly deterministic
# (real web apps do not boot at the exact same instant every restart)
sleep "0.$(( (RANDOM % 5) + 2 ))"   # 0.2s – 0.6s
exec bash /opt/boot.sh "$@"
