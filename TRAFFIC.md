# AIZEN | traffic shaping: make the container look like an ordinary web app on every axis
# (connection reuse, HTTP/2 multiplexing, modest concurrency, no raw-TCP quirks)
#
# The pattern a PaaS sees from a healthy web app:
#   - a handful of long-lived TLS connections (browser tabs), reused, not thousands of short ones
#   - moderate concurrency, bursty, with quiet periods
#   - responses that look like a website: real status codes, cache headers, a mix of small/large bodies
#   - no idle TCP sockets lying open between requests
#
# What we do here:
#   1. nginx keeps connections to Xray warm (upstream keepalive) so each user is one TLS session, not many
#   2. XHTTP with HTTP/2 multiplexing: one connection carries many requests (like a browser loading assets)
#   3. per-IP concurrency cap that is generous but finite (no single user opens 200 streams)
#   4. quiet defaults: no Reality/TCP-proxy noise unless you turn it on
#   5. the site itself answers with realistic headers (cache, ETag, compression) so even a probe sees a website

# --- nginx: keep upstream connections warm (already in nginx.tpl, shown here as the pattern) ---
# upstream realtime_v { server 127.0.0.1:2008 keepalive 64; }
# upstream realtime_v_su { server 127.0.0.1:2009 keepalive 32; }
# server { keepalive_requests 100000; keepalive_timeout 300s; }

# --- XHTTP: multiplexed, padded, authenticated (set by runtime_build.py) ---
# "xmux": { "maxConcurrency": "16-32", "maxConnections": 0, "cMaxReuseTimes": "64-128",
#           "hMaxRequestTimes": "600-900", "hMaxReusableSecs": "1800-3000", "hKeepAlivePeriod": 0 }
# "xPaddingBytes": "200-1500"   -> every request/response has random padding, sizes look like ordinary web traffic

# --- realistic response headers on the site (set by aizen_site.py) ---
# Cache-Control, ETag, gzip, X-Content-Type-Options, Referrer-Policy, CSP -> a website, not an open proxy

# --- concurrency caps (set by boot.sh / nginx) ---
# per-IP: AIZEN_RELAY_MAX_CONN (optional), limit_req on login only
# the realtime paths have NO hard cap: a website can have many connections

## Stage 2: browser-like by default
- XHTTP paths are real path segments now (no `/e` suffix), so a proxy log or an edge probe sees
  `/api/v2/telemetry/batch/<uuid>` words that exist on any realtime API.
- XHTTP multiplexing is browser-like: `maxConcurrency 4-8`, a few request times per connection,
  60 s keepalive between requests (`hKeepAlivePeriod`), so one TLS session carries the day and the
  connection is dropped when the page goes quiet.
- Padding is 100-800 bytes (was 200-1500) so bodies stay in the same range as a normal API reply.
- `keepalive_timeout 120s`: idle browser tabs are dropped after two minutes, the normal web default.
- QUIC (UDP) is not used from this host; the only thing on the wire is HTTP over TLS.
- WebSocket / HTTPUpgrade are still there for apps that prefer them; XHTTP is the default pick.

## Stage 3: per-install fingerprint + a believable API surface
- Multiplexing shape, padding range and WebSocket heartbeat are now picked per install
  (hash of site index + domain): two deployments never share the same traffic fingerprint.
- The realtime paths answer with website-like headers (Cache-Control: no-store,
  X-Content-Type-Options: nosniff, Referrer-Policy) so a probe sees a normal web app.
- Small public API surface the site would plausibly have: `/api/v1/status` and
  `/api/v1/version` return plain JSON — a website with a status endpoint is ordinary.
- Decoy site now has six product personalities (sync, video, cdn, weather, cicd, collab),
  one picked per install and kept in the volume.

## Stage 4: HTTP/2, stronger warm connections, own error pages, more variety
- The public listener now speaks HTTP/2 (`listen ... http2`), like any modern website origin.
- Warm-connection pool to the core doubled (keepalive 128/64, requests 200k, idle 600 s) and the
  server keepalive raised to 180 s: fewer handshakes, longer-lived sessions, browser-like.
- Errors on the realtime paths (404/500) are rendered as the website's own pages — `proxy_intercept_errors on`
  in the WebSocket/HTTPUpgrade include too — so a probe never sees a default nginx error page.
- More preset variety: 7 multiplexing shapes, 7 padding ranges, 7 heartbeat values; the shape is
  still picked per install (hash of site index + domain).
- Torrent-port blocking widened: 6881-6889, 6969, 1214, 4117, 4242, 4661-4666, 13000-13020, 51413.
- The decoy site now has ten product personalities (sync, video, cdn, weather, cicd, shipping,
  finance, pm, messaging, collab); one is picked per install and kept in the volume.

## Stage 5: encrypted bundle, no default login, more privacy
- `bundle.dat` is no longer plain gzip+base64: it is an "ENCS" stream-cipher body
  (SHA-256 keystream, 16-byte nonce) around gzip(JSON); the key comes from `BUNDLE_KEY`
  or `bundle.key`, with a built-in default so a deploy never breaks. `hydrate.py` accepts
  both the encrypted form and legacy plain gzip.
- Fresh installs without `AIZEN_ADMIN_USER/PASS` no longer get `admin/admin`: the first
  login is a random password written only to `/var/lib/marzban/aizen_admin.txt`.
- Ten built-in decoy products; per-install random transport paths; egress/traffic shaping
  from Stages 2-4 stays in place.
