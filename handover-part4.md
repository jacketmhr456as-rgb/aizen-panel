## ۶. متغیرهای محیطی — جدول کامل

| Variable | Default | توضیح |
|---|---|---|
| `AIZEN_MODE` | `edge` | `edge`: پشت HTTPS edge مدیریتی روی 8080؛ `vps`: خودش TLS روی یک پورت |
| `AIZEN_PUBLIC_PORT` | `443` | پورت عمومی در حالت vps |
| `AIZEN_INNER_PORT` | (install.sh) | vps=PORT، edge=8080 |
| `AIZEN_BIND` | `0.0.0.0` | bind در compose |
| `PORT` | `8080` | ENV داخل Dockerfile |
| `PANEL_DOMAIN` / `RAILWAY_PUBLIC_DOMAIN` | auto | hostname عمومی |
| `AIZEN_BRAND` | `AIZEN` | نام در کنسول و صفحه‌ی اشتراک |
| `AIZEN_SITE_SOURCE` | empty | آینه‌کردن سایت موجود به جای built-in |
| `AIZEN_PANEL_PATH` | random `/admin/<32hex>` | مسیر ثابت کنسول (12+ کاراکتر) |
| `AIZEN_PANEL_PATH_DEFAULT` | — | اجبار یک پیش‌فرض ثابت built-in |
| `AIZEN_ADMIN_USER` / `AIZEN_ADMIN_PASS` | رمز تصادفی در اولین boot | login ثابت و دائمی |
| `RESET_ADMIN_PASSWORD` | `0` | یک‌بار `1` → reset، بعد حذف |
| `AIZEN_QUIET` | `1` | لاگ پلتفرم فقط وب‌سرور ساده؛ لاگ واقعی خصوصی در volume |
| `AIZEN_XPADDING`, `AIZEN_BRAND_FA`, `AIZEN_CHANNEL`, `AIZEN_EXTRA_DOMAINS`, `AIZEN_REALITY_SNI` | — | سوئیچ‌های اضافه |
| `AIZEN_DATA_DIR` | `/var/lib/marzban` | دایرکتوری داده |
| `AIZEN_RUN_DIR` | `/run/aizen` | دایرکتوری runtime |
| `XRAY_SUBSCRIPTION_PATH` | — | override مسیر اشتراک |
| `BUNDLE_KEY` / `BUNDLE_KEY_FILE` | `aizen-bundle-v2` | کلید رمز bundle |
| `BUNDLE_PATH` / `BUNDLE_OUT` | `/opt/bundle.dat` / `/opt` | مسیر bundle و خروجی hydrate |
| `DOCTOR_TG_TOKEN` / `DOCTOR_TG_CHAT` | — | Telegram alert (همان bot «AIZEN Doctor») |
| `DASHBOARD_PATH` | `/dashboard/` | مسیر dashboard برای healthz |
| `UVICORN_HOST` / `UVICORN_PORT` | `127.0.0.1` / `8000` | پنل Marzban |
| `XRAY_JSON` | `/var/lib/marzban/runtime.json` | config تولیدی Xray |
| `SQLALCHEMY_DATABASE_URL` | `sqlite:////var/lib/marzban/db.sqlite3` | دیتاستور |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `43200` | 30 روز |
| `CUSTOM_TEMPLATES_DIRECTORY` | `/opt/aizen/templates/` | قالب‌های سفارشی |
| `SUBSCRIPTION_PAGE_TEMPLATE` | `subscription/index.html` | قالب صفحه‌ی اشتراک |
| `AIZEN_REPO` / `AIZEN_BRANCH` / `AIZEN_DIR` | GitHub repo / `main` / `/opt/aizen-panel` | install.sh |

---

## ۷. داده‌ها: volume و runtime

**داخل `/var/lib/marzban/` (volume):**
- `aizen.json` + `aizen.json.bak` — هویت نصب (مسیرها، key، site index)؛ `.broken` اگر خراب باشد
- `db.sqlite3` — دیتاستور Marzban (مدل‌های `Admin`، `User`)
- `aizen_admin.txt` — username/password ادمین فعلی (0600، فقط با shell دسترسی)
- `aizen_resellers.json` + `.bak` — meta نمایندگی‌ها (title, max_users, quota, expire, enabled, note, burned, created, killed, domain, alerts, log)
- `aizen_panel.txt` — آدرس پنل (توسط `install.sh info` خوانده می‌شود)
- `logs/app.log` — لاگ خصوصی واقعی
- `runtime.json` — config Xray تولیدی (`XRAY_JSON`)

**داخل `/run/aizen/` (موقت، هر boot):**
- `aizen.json` — خروجی `aizen_paths.py` برای helperها
- `system.json` — credential ادمین سیستم `aizen-system` (رمز هر start rotate)

**داخل `/opt/` (از bundle hydrate می‌شود):**
`boot.sh`, `nginx.tpl`, `runtime_build.py`, `route_sync.py`, `watchdog.py`, `runtime.json`, `anchor.json` + فایل‌های کپی‌شده: `hydrate.py`, `ensure_admin.py`, `aizen_api.py`, `aizen_paths.py`, `aizen_site.py`, `bundle.dat`

**داخل `/opt/aizen/`:**
`sit` (سایت buildشده)، `aizen.css`, `aizen.js`, `sub.tpl.html`, `templates/subscription/index.html`, `donate.golden.html`, `donate-config.golden.js`, `fonts/Vazirmatn-*.woff2`

---

## ۸. تصمیم‌های طراحی — تاریخچه‌ی traffic shaping (5 stage)

**الگوی یک وب‌اپ سالم که PaaS می‌بیند:** چند اتصال TLS طولانی و بازاستفاده‌شده؛ concurrency متوسط و bursty با دوره‌های سکوت؛ responseهایی که مثل سایت است (status واقعی، cache header، ترکیب bodyهای کوچک/بزرگ)؛ بدون socket بی‌کار باز.

- **Stage 1 — پلتفرم:** سایت + gateway + کنسول + volume.
- **Stage 2 — browser-like:** مسیرهای XHTTP واقعی (بدون پسوند `/e`) مثل `/api/v2/telemetry/batch/<uuid>`؛ multiplexing مرورگرونوع (`maxConcurrency 4-8`، چند request per connection، `hKeepAlivePeriod 60s`)؛ padding 100–800 بایت؛ `keepalive_timeout 120s`؛ QUIC (UDP) استفاده نمی‌شود — فقط HTTP over TLS. WebSocket/HTTPUpgrade هنوز هستند ولی XHTTP انتخاب پیش‌فرض.
- **Stage 3 — per-install fingerprint:** شکل multiplexing، بازه‌ی padding و heartbeat هر نصب از hash(site index + domain) انتخاب می‌شود — دو deploy هرگز fingerprint مشترک ندارند. مسیرهای realtime با هدرهای سایت‌مانند (Cache-Control: no-store, nosniff, Referrer-Policy). API عمومي کوچک: `/api/v1/status` و `/api/v1/version` JSON ساده.
- **Stage 4 — HTTP/2 و تنوع:** listener عمومی HTTP/2 (`listen ... http2`)؛ pool اتصالات گرم به هسته دو برابر (keepalive 128/64، requests 200k، idle 600s)؛ server keepalive 180s؛ خطاها با صفحه‌ی خود سایت؛ 7 شکل multiplexing × 7 بازه‌ی padding × 7 heartbeat؛ **torrent port blocking**: 6881–6889، 6969، 1214، 4117، 4242، 4661–4666، 13000–13020، 51413؛ decoy site با 10 شخصیت.
- **Stage 5 — bundle رمز و privacy:** bundle.dat دیگر gzip+base64 ساده نیست → **ENCS** (stream cipher SHA-256 + gzip) با کلید از `BUNDLE_KEY` یا `bundle.key` یا پیش‌فرض built-in؛ نصب تازه بدون env credentials دیگر admin/admin نمی‌گیرد → رمز تصادفی فقط در `/var/lib/marzban/aizen_admin.txt`.

**تصمیم‌های امنیتی کلی:**
- کنسول روی مسیر تصادفی + کوکی HTTP-only؛ بدون کوکی → API و assetهای کنسول 404 معمولی سایت.
- بدون default credential؛ login rate limited (12 req/min در proxy layer + 10 شکست/5min در aizen_api).
- HSTS, CSP, X-Frame-Options, Referrer-Policy, Permissions-Policy, nosniff روی همه‌ی پاسخ‌ها.
- gzip + ETag + long-lived caching برای assetها.
- لاگ خصوصی: `AIZEN_QUIET=1` → لاگ پلتفرم فقط وب‌سرور ساده؛ لاگ کامل در volume.
- ادمین سیستم مخفی (`aizen-system`) با رمز rotate شده‌ی هر boot.
- password hashing با bcrypt؛ محدودیت 72 بایت.
- DNS/QR محلی (segno) — بدون سرویس خارجی.

---

## ۹. استقرار

**Railway (edge mode):**
1. پروژه‌ی جدید از این ریپو؛ Railway `Dockerfile` را build می‌کند.
2. volume دائمی روی `/var/lib/marzban`.
3. **Settings → Networking:** دامنه‌ی عمومی برای پورت **8080**.
4. Variables:
   ```env
   AIZEN_MODE=edge
   PORT=8080
   PANEL_DOMAIN=your-app.up.railway.app
   AIZEN_ADMIN_USER=you
   AIZEN_ADMIN_PASS=a-long-strong-password
   ```
5. Deploy. لاگ deploy نشان می‌دهد وب‌سرور بالا آمده (`[web] starting`, `[web] listening on :8080`) و یک خط account (`account: fixed login` یا `account: initial login`). **یک replica** اجرا کن (دیتاستور SQLite روی volume).

**هر VPS لینوکسی:**
```bash
bash <(curl -fsSL https://raw.githubusercontent.com/jacketmhr456as-rgb/aizen-panel/main/install.sh)
# یا با گزینه‌ها:
bash install.sh --domain example.com --port 443
```
