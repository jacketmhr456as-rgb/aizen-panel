یک پورت TCP باز کن (پیش‌فرض 443)، بعد به‌عنوان root اجرا کن. installer Docker را در صورت نیاز نصب می‌کند، پورت را در ufw/firewalld باز می‌کند، image را build می‌کند و آدرس کنسول + رمز اولیه را چاپ می‌کند. بدون دامنه → hostname رایگان `IP.sslip.io`.

**Docker Compose (محلی/VPS):**
```bash
git clone https://github.com/jacketmhr456as-rgb/aizen-panel.git
cd aizen-panel
docker compose up -d --build
docker compose logs -f
```

**مدیریت:**
```bash
bash /opt/aizen-panel/install.sh info       # آدرس کنسول و رمز
bash /opt/aizen-panel/install.sh logs       # دنبال‌کردن لاگ
bash /opt/aizen-panel/install.sh update     # pull و rebuild
bash /opt/aizen-panel/install.sh restart
bash /opt/aizen-panel/install.sh uninstall
```

---

## ۱۰. نکات مهم برای تغییرآینده‌های بعدی (Dam‌ها)

1. **`aizen_api.py` و `ensure_admin.py` فقط داخل کانتینر کار می‌کنند** — به `/code` (Marzban) و مدل‌های `app.db` import دارند. بیرون از کانتینر execute نمی‌شوند.
2. **مدل‌های Marzban که استفاده می‌شوند:** `Admin` (username, hashed_password, is_sudo, created_at, password_reset_at) و `User` (admin_id, used_traffic, data_limit, username, expire, status, links, subscription_url, online_at, on_hold_expire_duration, data_limit_reset_strategy). اگر Marzban آپدیت شود این fields را چک کن.
3. **bundle رمز:** کلید پیش‌فرض `aizen-bundle-v2` است. `BUNDLE_KEY` یا فایل `bundle.key` آن را عوض می‌کند. `hydrate.py` هم ENCS و هم gzip plain قدیمی را قبول می‌کند. فایل‌های داخل bundle (boot.sh, nginx.tpl, runtime_build.py, route_sync.py, watchdog.py, runtime.json, anchor.json) **در ریپو به‌صورت plaintext نیستند** — برای تغییرشان باید bundle را دوباره build کنی (`python3 bundle.py`).
4. **Legacy volume:** وجود `aizen_path` یا `db.sqlite3` یعنی نصب قدیمی → مسیرهای `/cdn/...` و sub=`sub` حفظ می‌شوند تا configهای قبلی users کار کنند. tagهای قدیمی (`آیزن | 𝗔𝗜𝗭𝗘𝗡`، `AIZEN CORE`) به `Core` migrate می‌شوند.
5. **Reseller store خراب هرگز «خالی» تلقی نمی‌شود** — وگرنه دفعه‌ی بعد همه‌ی نمایندگی‌ها پاک می‌شوند. `.bak` همیشه هم‌محتوا با فایل اصلی نوشته می‌شود.
6. **`password_reset_at` با microsecond صفر می‌شود** — تا tokenهای صادرشده فوراً بعد از تغییر رمز/نام معتبر بمانند. `kill_sessions(strict=True)` یک ثانیه جلو می‌رود تا token همان ثانیه هم بمیرد.
7. **`sub.html` یک Jinja template است** — توسط Marzban با `CUSTOM_TEMPLATES_DIRECTORY` و `SUBSCRIPTION_PAGE_TEMPLATE=subscription/index.html` رندر می‌شود. فیلدهای `{{ user.* }}` باید با مدل User هم‌خوان باشند. placeholder `__AIZEN_BRAND__` را boot با env `AIZEN_BRAND` عوض می‌کند.
8. **`aizen.js` منتظر `window.AIZEN_PANEL` است** — nginx این متغیر را با مسیر مخفی پنل inject می‌کند. اگر nginx تنظیم نشود، fallback `/` است.
9. **Dockerfile پچ Marzban می‌زند** (`json.dumps` با separators فشرده در `app/subscription/v2ray.py`) — اگر Marzban آپدیت شد، این پچ را دوباره اعمال کن (وگرنه لینک اشتراک `+` encode می‌کند و config خراب می‌شود).
10. **includeهای nginx به متغیر `$conn_up` وابسته‌اند** (در `upgrade.inc`) — این متغیر در `nginx.tpl` داخل bundle تعریف می‌شود.
11. **healthz را `aizen_api.py` سرو می‌کند** نه nginx — اگر سرویس بالا نیاید، Railway/Compose container را restart می‌کند.
12. **install.sh منتظر `panel:  https://` (دو فاصله) در docker log است** — اگر فرمت لاگ عوض شود، waiting بی‌پایان می‌شود.
13. **Railway: فقط یک replica** — دیتاستور SQLite روی volume است؛ چند replica یعنی تداخل.
14. **multi-arch:** Dockerfile با `ARG BASE_IMAGE` و نگاشت arch برای Caddy (amd64/arm64/386/armv7) ساخته شده — arm32 (armhf→armv7) را هم پوشش می‌دهد.
15. **QR اختیاری است** — اگر `segno` نصب نشود دکمه‌ی QR خودش را پنهان می‌کند (build نمی‌شکند). فونت Vazirmatn هم اگر دانلود نشود از system font استفاده می‌شود.
16. **configهای شماره‌دار:** commit `97bf3f0` نام‌های `AIZEN1, AIZEN2...` را برای configها اضافه کرد (numbered config names).

---

## ۱۱. تاریخچه‌ی Git (10 commit)

| Hash | پیام |
|---|---|
| `6891974` | Fix XHTTP 404 shadowing, mask core process, restart cooldown, multi-template site, admin login fix |
| `99f5f92` | Stage 5: encrypted runtime bundle (stream cipher + gzip), random first-login password, docs |
| `7e92bf4` | Stage 4: HTTP/2 listener, stronger keepalive, own error pages, more presets, ten decoy sites |
| `1b6e595` | Stage 3: per-install traffic fingerprint, website-like realtime headers, public API surface, six decoy sites |
| `955a18b` | Stage 2 shaping: browser-like XHTTP (real path, low concurrency, short keepalive), QUIC off, docs |
| `229fee9` | Traffic shaping: login fallback fix, connection tuning, traffic notes |
| `d9f751d` | Document deploy log lines |
| `97bf3f0` | Numbered config names (AIZEN1, AIZEN2...), torrent-port blocking, AIZEN brand default |
| `627a93c` | Account login and branding fixes |
| `8146c6e` | Aizen web platform |

---

## ۱۲. خلاصه‌ی یک‌خطی برای AI

> Aizen یک کانتینر Docker بر پایه‌ی Marzban v0.8.4 است که یک پنل مدیریت پراکسی V2ray/Xray را دور یک سایت استاتیک decoy با ۱۰ شخصیت محصول می‌پیچد؛ ترافیک را با XHTTP/HTTP2/padding و fingerprint per-install شبیه وب‌اپ عادی می‌کند؛ کنسول ادمین را روی مسیر مخفی `/admin/<32hex>` با کوکی و rate limit نگه می‌دارد؛ یک سرویس داخلی پایتون (`aizen_api.py` روی :8090) Account change، QR، سیستم نمایندگی با سقف users/quota/expire و gate شفاف جلوی API پنل را供给 می‌کند؛ runtime files را در یک bundle رمز (`ENCS` = SHA-256 stream cipher + gzip) نگه می‌دارد که در boot با `hydrate.py` به `/opt` باز می‌شود؛ و روی Railway (edge، پورت 8080) یا VPS (vps، پورت 443 با Caddy) با `install.sh` یک‌دستی مستقر می‌شود. UI پیش‌فرض فارسی/RTL است.

---

*سند تولیدشده توسط nanoMuse — 2026-12-24*
