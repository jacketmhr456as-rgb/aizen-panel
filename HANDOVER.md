# Aizen Panel — سند تحویل کامل پروژه

> این سند همه‌ی چیزی را که درباره‌ی ریپوی `jacketmhr456as-rgb/aizen-panel` لازم داری یک‌جا جمع کرده: معماری، جریان اجرا، نقش هر فایل، متغیرهای محیطی، تصمیم‌های طراحی و دام‌هایی که هر تغییرآینده‌ای (انسان یا AI) باید بداند. اگر این سند را به هر هوش مصنوعی بدهی، از معماری تا ته ماجرا را می‌فهمد.

---

## ۱. پروژه در یک پاراگراف

**Aizen** یک پلتفرم وب‌هاستِ خودمیزبان (self-hosted) در یک کانتینر Docker است که روی شانه‌ی **Marzban v0.8.4** (یک پنل مدیریت پراکسی V2ray/Xray) سوار شده و آن را دور یک «وب‌سایت محصول» می‌پیچد تا ترافیکش دقیقاً مثل یک وب‌اپ عادی دیده شود: یک سایت استاتیک سریع با nginx، یک API بلادرنگ (WebSocket / HTTP Upgrade / HTTP/2 streaming) روی مسیرهای غیرقابل‌حدس، و یک کنسول ادمین با مسیر مخفی. داده‌ها در یک volume نگه داشته می‌شوند و روی Railway یا هر VPS لینوکسی با Docker مستقر می‌شود. زبان پیش‌فرض پنل و صفحات کاربری **فارسی (RTL)** است.

**هدف پنهان پروژه (از TRAFFIC.md):** ترافیک کانتینر باید در همه‌ی محورها مثل یک وب‌اپ معمولی به نظر برسد — اتصالات طولانی و بازاستفاده‌شده، نه هزاران اتصال کوتاه؛ HTTP/2 multiplexing؛ حجم تصادفی (padding)؛ بدون سرویس raw-TCP مگر کاربر روشنش کند.

---

## ۲. استک تکنولوژی

| لایه | technology |
|---|---|
| تصویر پایه | `gozargah/marzban:v0.8.4` (پنل Marzban: FastAPI + SQLAlchemy + SQLite) |
| گیت‌وی وب | nginx (با ماژول stream برای SNI routing) |
| TLS در حالت VPS | Caddy (دارتخودکار؛ خودکار دانلود می‌شود در Dockerfile) |
| هسته‌ی پراکسی | Xray (inboundها روی پورت‌های 2001–2009) |
| پایتون داخلی | `http.server` (بدون فریم‌work) برای سرویس حساب/نمایندگی |
| hashes رمز | passlib + bcrypt |
| QR | `segno==1.6.6` (pip، اختیاری) |
| فونت | Vazirmatn v33.003 (داخل image، حتی اگر Google Fonts فیلتر باشد) |
| دیتاستور | SQLite روی volume: `/var/lib/marzban/db.sqlite3` |
| استقرار | Docker / Docker Compose / Railway |

---

## ۳. معماری و جریان درخواست

```
                 HTTPS edge (Railway) یا :443 (VPS، TLS با Caddy)
                                │
                          gateway (nginx)
            ┌───────────────────┼────────────────────┐
        سایت استاتیک        endpointهای بلادرنگ      کنسول ادمین (مسیر مخفی
       /assets, docs       /api/v2/telemetry/*      + کوکی، rate limited)
            │                   │                    │
       built site          هسته‌ی app :2001-2009    ادمین service :8090
            │                   │                    │
            └───────────── شبکه‌ی خصوصی ──────────────┘
                                │
                     /var/lib/marzban (volume)
```

- **nginx** روی پورت عمومی (8080 در edge، 443 در vps) همه‌چیز را جمع می‌کند:
  - مسیرهای سایت → فایل‌های استاتیک buildشده توسط `aizen_site.py`
  - مسیرهای telemetry → پروکسی به هسته‌ی Xray با `transport.inc` / `upgrade.inc` / `api-forward.inc`
  - مسیر `/admin/<32hex>` → پنل Marzban روی `127.0.0.1:8000`
  - `/aizen-api/…` → سرویس داخلی `aizen_api.py` روی `127.0.0.1:8090`
- **پنل Marzban (uvicorn)** روی `127.0.0.1:8000` می‌نشیند (UVICORN_HOST/PORT در Dockerfile).
- **aizen_api.py** روی `127.0.0.1:8090` — سرویس حساب کاربری، QR، نمایندگی‌ها و «gate» شفاف جلوی API پنل.
- **Xray** inboundهایش روی `2001-2009` (از TRAFFIC.md: upstreamهای realtime_v روی 2008 و 2009 با keepalive).
- خطاهای مسیرهای بلادرنگ (404/500) با `proxy_intercept_errors on` به صفحات خودِ سایت رندر می‌شوند — هرگز صفحه‌ی پیش‌فرض nginx دیده نمی‌شود.

> ⚠️ **نکته:** در دیاگرام README نوشته «admin service :8000» ولی در کد، پنل Marzban روی **:8000** و سرویس aizen_api روی **:8090** است. کد درست است؛ README ساده‌سازی کرده.

---

## ۴. ترتیب بوت (Boot sequence)

1. `ENTRYPOINT ["/start.sh"]` →
2. `start.sh`: اگر `/opt/bundle.dat` بود → `python3 /opt/hydrate.py` (bundle رمز را به `/opt` باز می‌کند) → `exec bash /opt/boot.sh`
3. `boot.sh` (داخل bundle، متنش در ریپو نیست): هویت را از `aizen_paths.py` می‌خواند، ادمین را از `ensure_admin.py` تنظیم می‌کند، سایت را با `aizen_site.py` می‌سازد، Xray config را از `runtime_build.py` تولید می‌کند، nginx را با `nginx.tpl` بالا می‌آورد، پنل Marzban و `aizen_api.py` را اجرا می‌کند.
4. `HEALTHCHECK` هر 30 ثانیه `curl http://127.0.0.1:8080/healthz` (که `aizen_api.py` جواب می‌دهد و وضعیت واقعی پنل را چک می‌کند).

**files inside the encrypted bundle** (plaintext فقط داخل کانتینر زنده، هرگز در image layer یا ریپو):
`runtime.json`, `anchor.json`, `runtime_build.py`, `route_sync.py`, `watchdog.py`, `boot.sh`, `nginx.tpl`

---

## ۵. معرفی فایل‌به‌فایل

### `install.sh` — نصب‌کننده و CLI مدیریت (142 خط)
- **دو حالت:** `vps` (پیش‌فرض، پورت 443، TLS خود با Caddy) و `edge` (پلتفرم HTTPS می‌دهد جلوی پورت، پیش‌فرض 8080؛ `--domain` اجباری).
- **دستورها:** `install` (پیش‌فرض)، `info`، `logs`، `update`، `restart`، `uninstall`.
- **گزینه‌ها:** `--port --domain --mode --brand --channel --reality-sni --panel-path --admin-user --admin-pass --dir --branch`
- env override: `AIZEN_REPO`, `AIZEN_BRANCH`, `AIZEN_DIR` (پیش‌فرض `/opt/aizen-panel`).
- اعتبارسنجی‌ها:
  - `--panel-path`: `^/[A-Za-z0-9/_-]{12,120}$`
  - `--admin-user`: `^[A-Za-z0-9_.@-]{3,32}$`
  - `--admin-pass`: بدون space, quote, `$`, backtick, backslash
- اگر Docker نباشد از `get.docker.com` نصب می‌کند؛ git را با apt/dnf/yum نصب می‌کند.
- پورت را با `ss` چک می‌کند (اگر کانتینری به نام `aizen` در حال اجرا باشد رد نمی‌شود).
- `.env` (chmod 600) می‌نویسد و **تنظیمات دستی اضافه‌ی کاربر را حفظ می‌کند** (grep معکوس روی `.env` قدیمی).
- فایروال: `ufw allow` یا `firewalld --add-port` اگر active باشند.
- بعد از `docker compose up -d --build` تا 90 بار × 4 ثانیه صبر می‌کند که `panel:  https://` (دو فاصله!) در docker log ظاهر شود.
- `uninstall`: تأیید متنی «YES» می‌خواهد، بعد `docker compose down -v` و حذف دایرکتوری.
- `show_info`: آدرس پنل را از `/var/lib/marzban/aizen_panel.txt` یا grep لاگ یا `docker logs` می‌خواند؛ username/password را از `aizen_admin.txt` نشان می‌دهد.

### `start.sh` (7 خط) — ورودی بوت
فقط bundle را hydrate می‌کند و به `/opt/boot.sh` واگذار می‌کند.

### `Dockerfile` (64 خط) — لایه‌به‌لایه
1. `ARG BASE_IMAGE=gozargah/marzban:v0.8.4` (multi-arch amd64/arm64)
2. `apt-get`: nginx, libnginx-mod-stream, curl, ca-certificates, procps
3. nginx tuning: `worker_connections 16384`, `multi_accept on`, `server_tokens off`, `worker_rlimit_nofile 65535`
4. **پچ Marzban:** `json.dumps(extra)` → `json.dumps(extra, separators=(",", ":"))` در `/code/app/subscription/v2ray.py` — چون JSON با space باعث می‌شد لینک اشتراک `+`encode کند و بعضی اپ‌ها config خراب import کنند.
5. `include /etc/nginx/edge-stream.conf;` + ساخت includeهای خالی (`client-ip.inc`, `forward.inc`, `legacy-routes.inc`, `listen-extra.inc`)
6. دانلود باینری **Caddy** (arch-aware: amd64/arm64/386/armv7) برای TLS حالت VPS — اگر دانلود فیل شود build نمی‌شکند
7. `COPY upgrade.inc transport.inc api-forward.inc /etc/nginx/`
8. `COPY bundle.dat.* hydrate.py ensure_admin.py aizen_api.py aizen_paths.py aizen_site.py /opt/` و **cat کردن قطعات bundle.dat.N → /opt/bundle.dat**
9. `COPY aizen.css aizen.js donate.html donate-config.js /opt/aizen/`
10. `sub.html` → `/opt/aizen/sub.tpl.html` **و** `/opt/aizen/templates/subscription/index.html`
11. نسخه‌های golden donate: `donate.golden.html`, `donate-config.golden.js`
12. `pip install segno==1.6.6` (QR؛ اگر فیل شود QR دکمه‌اش خودش را پنهان می‌کند)
13. دانلود فونت **Vazirmatn v33.003** (Regular/Medium/Bold woff2) → `/opt/aizen/fonts/`
14. `COPY start.sh /start.sh` + رفع CRLF + `chmod -R a+rX /opt/aizen`
15. **ENV:** `PORT=8080`, `UVICORN_HOST=127.0.0.1`, `UVICORN_PORT=8000`, `XRAY_JSON=/var/lib/marzban/runtime.json`, `SQLALCHEMY_DATABASE_URL=sqlite:////var/lib/marzban/db.sqlite3`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES=43200` (30 روز), `CUSTOM_TEMPLATES_DIRECTORY=/opt/aizen/templates/`, `SUBSCRIPTION_PAGE_TEMPLATE=subscription/index.html`
16. `EXPOSE 8080`, `HEALTHCHECK /healthz`, `ENTRYPOINT ["/start.sh"]`

### `docker-compose.yml` (36 خط)
- سرویس `aizen`: build از Dockerfile، `container_name: aizen`، `restart: always`، `env_file: .env` (required: false)
- envها: `AIZEN_MODE` (پیش‌فرض vps)، `AIZEN_PUBLIC_PORT` (443)، `PANEL_DOMAIN`
- ports: `${AIZEN_BIND:-0.0.0.0}:${AIZEN_PUBLIC_PORT:-443}:${AIZEN_INNER_PORT:-443}`
- volume: `aizen-data:/var/lib/marzban`
- `ulimits.nofile: 65535`، sysctls: `somaxconn=4096`, `tcp_tw_reuse=1`
- logging: json-file، `max-size 10m`, `max-file 3`

### `railway.json`
`builder: DOCKERFILE`، `healthcheckPath: /healthz`، `healthcheckTimeout: 300`، `restartPolicyType: ALWAYS`.

### `aizen_paths.py` (129 خط) — هویت هر نصب
**یک‌بار ساخته می‌شود و در volume برای همیشه می‌ماند.** خروجی: خط‌های `export` برای start.sh + `/run/aizen/aizen.json`.

- مسیر داده: `AIZEN_DATA_DIR` (پیش‌فرض `/var/lib/marzban`)؛ فایل هویت `aizen.json` + نسخه‌ی پشتیبان `.bak` + `.broken` اگر خراب باشد.
- **تشخیص legacy:** وجود فایل `aizen_path` یا `db.sqlite3` → نصب قدیمی.
- **Schema هویت:**
  ```json
  {"version":1, "panel":"/admin/<32hex>", "key":"<48hex>", "site":<0-9>,
   "legacy":bool, "sub":"...", "tag":"Core",
   "core":"/api/v2/telemetry/stream/<uuid>", "v":".../socket/...", "m":".../events/...",
   "t":".../ingest/...", "u":".../control/...", "x":".../batch/...", "s":".../sync/..."}
  ```
- **نصب جدید:** panel = `/admin/<16 bytes hex>`؛ sub = `d/<hex6>`؛ هفت مسیر endpoint زیر `/api/v2/telemetry/` با UUID (122 بیت تصادفی).
- **Legacy:** مسیرها `/cdn/<legacy_id>` و زیرمسیرهای `v,m,t,u,x,s`؛ sub = `"sub"`.
- **tag migration:** `آیزن | 𝗔𝗜𝗭𝗘𝗡` (LEGACY_TAG) یا `AIZEN CORE` (NEW_TAG) → `Core` (TAG) — نام inbound که در پنل نشان داده می‌شود.
- `valid()`: بررسی regex مسیرها (`^/[A-Za-z0-9/_-]{3,120}$`)، یکتایی، `key` = `[a-f0-9]{32,64}`، `sub` = `[A-Za-z0-9/_-]{3,64}`.
- **Override از env (هرگز ذخیره نمی‌شود):** `XRAY_SUBSCRIPTION_PATH` → sub؛ `AIZEN_PANEL_PATH` → panel؛ `AIZEN_PANEL_PATH_DEFAULT` → پیش‌فرض مسیر panel.
- **Exports:** `AIZEN_PANEL`, `AIZEN_KEY`, `AIZEN_SUB`, `AIZEN_TAG`, `AIZEN_SITE`, `AIZEN_LEGACY`, و `AIZEN_P_CORE/V/M/T/U/X/S`.
- نوشتن اتمی: tmp + fsync + `os.replace`، chmod 0600.

### `aizen_site.py` (279 خط) — سازنده‌ی سایت استاتیک
- **Usage:** `python aizen_site.py <out_dir> <profile_index> <domain>`
- **۱۱ پروفایل محصول** (در کد ۱۰ تا + انتخاب تصادفی): Northbeam (sync)، Lumora (video)، Parcelwave (cdn)، Solstice (weather)، Forge (cicd)، Harbor (shipping)، Ledgerline (finance)، Orchard (pm)، Signalbox (messaging)، Tidepool (collab). هر کدام: name, color, accent, kind, tag, lead, 4 feature, 3 plan, 2–3 blog post.
- **تصادفی per-install با seed قطعی:** `R = Random(sha256(f"{IDX}:{DOMAIN}"))` → THEME (aurora/minimal/editorial/mono)، CITY (۱۰ شهر اروپایی)، FOUNDED (2016–2021)، TEAM (14–64)، VER (x.y.z). دو نصب هرگز یک fingerprint ندارند.
- **صفحات تولیدشده:** index, pricing, docs, blog (+ صفحه‌ی هر post)، changelog, about (با privacy/terms/contact)، status, login, signup, `404.html` + `__aizen_404.html`, `__aizen_50x.html`
- **SEO:** robots.txt (Disallow: /api/, /login/, /signup/)، sitemap.xml، canonical، Open Graph، `.well-known/security.txt`، site.webmanifest، favicon.svg + **favicon.ico دست‌ساز با struct** (BMP 16×16 32-bit).
- **assets:** `site.css` (با light/dark از prefers-color-scheme)، `site.js` (فرم‌های login/signup جعلی با تأخیر تصادفی)، `assets/.headers` → `Cache-Control: public, max-age=31536000, immutable`.
- صفحات login/signup **واقعاً کار نمی‌کنند** — فقط UI هستند (JS فقط پیام جعلی نشان می‌دهد). ورود واقعی در کنسول ادمین است.

### `aizen_api.py` (1006 خط) — سرویس حساب/نمایندگی/gate
سرور HTTP روی `127.0.0.1:8090` (در nginx پشت `/aizen-api/`). `sys.path.insert(0, "/code")` — یعنی **حتماً داخل کانتینر Marzban اجرا می‌شود** و به مدل‌های `app.db` و `app.db.models.Admin` و `app.db.models.User` وصل است.

**Endpointها:**
| Method | Path | کار |
|---|---|---|
| GET | `/healthz` | چک واقعی پنل: `urlopen(PANEL + DASHBOARD_PATH)` → 200 `{"status":"ok"}` یا 503 `{"status":"starting"}` |
| GET | `/health` | `{"ok": true}` ساده |
| GET | `/qr?d=<data>` | QR SVG با segno (حداکثر 3000 کاراکتر)، cache 1 ساعت |
| POST | `/account` | تغییر username/password ادمین |
| GET | `/lock-status?u=<user>` | وضعیت قفل login |
| GET | `/me` | info نمایندگی خودِ فراخوان |
| GET/POST | `/resellers` | لیست / ساخت نمایندگی |
| PUT/DELETE | `/resellers/<name>` | ویرایش / حذف |
| POST | `/resellers/<name>/charge` | شارژ سریع (GB + days + users) |
| GET | `/resellers/<name>/history` | تاریخچه فعالیت |
| GET | `/donate-page`, `/donate-config.js` | استاتیک با fallback |
| * | `/api/*` | **gate شفاف** جلوی API پنل |

**`change()` (تغییر نام کاربری/رمز):**
1. رمز فعلی را با `panel_login()` (POST به `/api/admin/token` پنل) چک می‌کند — 5 بار رمز فعلی غلط → قفل 5 دقیقه‌ای برای آن حساب.
2. نام جدید را با `USER_RE = ^[A-Za-z0-9_.@-]{3,32}$` اعتبارسنجی؛ `aizen-system` رزرو است (403).
3. رمز جدید: الزامی، حداکثر **72 بایت** (محدودیت bcrypt).
4. در **یک تراکنش**: rename + re-hash (bcrypt) — ادمین همه‌ی usersش را نگه می‌دارد. `is_sudo` دست نمی‌خورد.
5. `password_reset_at` = `datetime.now(timezone.utc)` **بدون microsecond** (به‌خاطر tokenهایی که فوراً بعدش صادر می‌شوند).
6. بعد commit، دوباره `panel_login` می‌زند تا token جدید برگرداند — **user هرگز kick out نمی‌شود**.
7. اگر reseller was renamed، متغیرهایش در `aizen_resellers.json` جابه‌جا می‌شود.

**سیستم نمایندگی (Reseller):**
- نماینده = ادمین عادی `is_sudo=False` که در `aizen_resellers.json` هست؛ فقط users خودش را می‌بیند.
- **Meta fields:** `title`(≤40)، `max_users`، `quota` (بایت؛ 0=نامحدود)، `expire` (unix؛ 0=هرگز)، `enabled`، `note`(≤200)، `burned` (ترافیک users حذف/reset شده که همچنان charge می‌شوند)، `created`، `killed`، `domain`(≤253).
- **charge = Σ max(limit, used) + burned** — ترافیک users حذف‌شده هم charge می‌ماند (`burn_before`/`burn_commit`).
- `MIN_CAPACITY = 10` برای max_users؛ حداقل quota معنادار = 1 MB (`1/1024` GB) — مقدار خیلی کوچک بی‌صدا «unlimited» نمی‌شود.
- `rs_load()`: فایل خراب **هرگز** خالی تلقی نمی‌شود (وگرنه دفعه‌ی بعد همه‌ی نمایندگی‌ها پاک می‌شوند) → `.bak` fallback؛ اگر هر دو خراب → `StoreBroken` → هیچ role‌ای دست نمی‌خورد.
- `rs_save()`: نوشتن اتمی فایل **و** نسخه‌ی پشتیبان یکسان (fsync + os.replace، chmod 0600).
- `rs_watch()` (thread، هر 30 ثانیه): نماینده‌ی منقضی/غیرفعال را با `kill_sessions(strict=True)` بیرون می‌اندازد؛ هر ~5 دقیقه `rs_alerts()` — هشدارهای once-until-change: `expired`, `expire_soon` (<3 روز)، `quota_full`, `quota_low` (≥90%)، `users_full` — از طریق Telegram (`DOCTOR_TG_TOKEN`/`DOCTOR_TG_CHAT`) و همیشه print.
- `kill_sessions`: `password_reset_at` را جلو می‌اندازد — `strict` = یک ثانیه جلو (token همان ثانیه هم می‌میرد)، معمولی = ثانیه‌ی جاری (login فوراً بعدی کار کند).
- `who(auth)`: از `/api/admin` پنل می‌پرسد username/is_sudo کیست — cache 20 ثانیه‌ای.

**gate شفاف جلوی `/api/*`:**
- **Login brute-force:** 10 شکست در 5 دقیقه per IP **یا** per username → 429 با `retry_after`, `locked_until`, `max`, `window` + هدر `Retry-After`. رمز درست counter آن account را پاک می‌کند. هشدار Telegram با throttle 30 دقیقه.
- `gate_check()`:
  - `/api/admin/token` POST: اگر name در resellers و state != active → 403 با پیام فارسی (`disabled`/`expired`).
  - نماینده‌ی محدود: GET آزاد؛ write وقتی active نیست → 403.
  - `DELETE /api/users/expired` bulk وقتی quota دارد → 403 (users باید یکی‌یکی حذف شوند تا charge их رد نشود).
  - `next_plan` وقتی quota دارد → 403 (وگرنه limit تدریجی بدون gate می‌گرفت).
  - `POST /api/user` و `PUT /api/user/<name>`: چک `max_users`؛ اگر quota دارد `data_limit` باید **> 0** باشد (وگرنه «unlimited» ممنوع)؛ `charge + new ≤ quota`.
- قفل per-agency هنگام write (`agency_lock`) — جلوی race از سقف‌ها.
- هدرهای hop-by-hop حذف می‌شوند: `connection, keep-alive, transfer-encoding, content-length, content-encoding, upgrade, te, trailer, proxy-authorization, proxy-authenticate` + `accept-encoding` روی request.
- `client_ip()`: اولویت `X-Aizen-Real` → اولین `X-Aizen-XFF` → `X-Aizen-Remote` (همه را nginx بازنویسی می‌کند، مرورگر نمی‌تواند جعل کند).
- بعد از write موفق: activity log در `aizen_resellers.json` (آخرین 80 رویداد per نماینده).

**سایر:** `clean_domain()` (حذف scheme، host:port→host، DOMAIN_RE)، `panel_domains()` (PANEL_DOMAIN + RAILWAY_PUBLIC_DOMAIN + AIZEN_EXTRA_DOMAINS)، `size_txt()` (300 MB / 1.5 GB / 2 TB)، `notify()` (Telegram، thread daemon، هرگز service را نمی‌شکند).

### `ensure_admin.py` (134 خط) — چرخه‌ی حیات ادمین در هر start
- **قانون‌ها:**
  - `AIZEN_ADMIN_USER` + `AIZEN_ADMIN_PASS` هر دو set → همان login **اجباری** در هر start (FIXED).
  - set نباشد، نصب اول → `admin` + **رمز تصادفی** `secrets.token_urlsafe(18)` (دیگر admin/admin پیش‌فرض نیست).
  - set نباشد، startهای بعد → ادمین فعلی **هرگز دست نمی‌خورد** (تغییر از منوی پنل برای همیشه می‌ماند).
  - `RESET_ADMIN_PASSWORD=1` + restart → reset به AIZEN_ADMIN_USER/PASS (یا admin + رمز جدید)؛ بعد متغیر را حذف کنند.
- رمز فعلی فقط در `/var/lib/marzban/aizen_admin.txt` (0600) — **هرگز در لاگ چاپ نمی‌شود**.
- username sanitize: `[^A-Za-z0-9_.@-]` حذف، ≤32؛ اگر <3 کاراکتر → `admin`.
- password <4 کاراکتر → رمز تصادفی جایگزین.
- **ادمین سیستم مخفی:** `aizen-system` با رمز تصادفی `token_urlsafe(24)` که **هر start rotate می‌شود** — برای support botها؛ credential در `/run/aizen/system.json` (0600).
- **Reseller awareness:** resellerها هرگز promote/reset نمی‌شوند؛ اگر `aizen_resellers.json` خراب باشد (`STORE_BROKEN`) هیچ role‌ای لمس نمی‌شود؛ اگر فقط reseller وجود دارد و یکی به نام `admin` است → هشدار «rename it to recover».
- bcrypt با `passlib.CryptContext(schemes=["bcrypt"])`؛ `is_sudo=True` برای owners؛ `password_reset_at` با microsecond صفر شده.

### `bundle.py` (40 خط) — bundler زمان build
- **Format:** `base64("ENCS" + nonce[16] + stream-cipher(body))` که `body = gzip(json)` و json = `{filename: content}` از `FILES = [runtime.json, anchor.json, runtime_build.py, route_sync.py, watchdog.py, boot.sh, nginx.tpl]`.
- **Stream cipher بدون وابستگی:** برای هر بلوک 32 بایتی `i`: `ks = SHA256(key + nonce + i.to_bytes(4,"big"))`؛ `out = data XOR ks`.
- **Key:** `BUNDLE_KEY` env → `bundle.key` file → `DEFAULT_KEY = "aizen-bundle-v2"` (همه با SHA-256 hash می‌شوند).
- خروجی: `bundle.dat` با خط‌شکنی 76 کاراکتری. اجرا: `python3 bundle.py [src_dir]`.

### `hydrate.py` (47 خط) — loader زمان容器 start
- `BUNDLE_PATH` (پیش‌فرض `/opt/bundle.dat`) → `BUNDLE_OUT` (پیش‌فرض `/opt`).
- whitespace در base64 تحمل می‌شود (`b"".join(split())`) و padding اضافه می‌شود (`"=" * (-len % 4)`).
- اگر body با `ENCS` شروع شود → XOR + gunzip؛ وگرنه **gzip plain قدیمی** (legacy) هم قبول.
- هر فایل با `os.replace` اتمی نوشته می‌شود، chmod **0600**.
- Plaintext فقط داخل کانتینر زنده — هرگز در image layer یا ریپو.

### `bundle.dat.0` … `bundle.dat.6` (7 قطعه)
bundle رمز در ریپو تکه‌تکه است؛ Dockerfile با `cat` همه را به `/opt/bundle.dat` برمی‌گرداند. (شش تا ~5929 بایت + آخری 5241.)

### `aizen.js` (1728 خط) — helper داشبورد Marzban
- **زبان:** اولین بازدید فارسی باز می‌شود (`localStorage.i18nextLng = "fa"`)؛ منوی زبان کار می‌کند و به‌خاطر سپرده می‌شود. `L4(fa, en, ru, zh)` i18n چهارزبانه؛ `dirOf()` RTL/LTR؛ `loc()` localeها (`fa-IR-u-nu-latn` و …).
- `window.AIZEN_PANEL` را از nginx می‌خواند (مسیر مخفی پنل) — اگر نبود `/`.
- منوی اصلی پنل (☰) گزینه‌ی **«تغییر نام کاربری و رمز عبور»** را اضافه می‌کند، با استایل خودِ پنل (همان کلاس‌ها، آیکون‌ها، دیالوگ، light/dark).
- مودال تغییر حساب: فیلدهای current username/password + new username/password؛ `tfetch` با timeout 20s؛ نمایش‌دهنده‌ی قدرت رمز (4 قاعده: lowercase, uppercase, digit, symbol)؛ دکمه‌ی رمز تصادفی قوی (`.jp-gen`) که نمایش می‌دهد تا نوشته شود؛ چشم‌ک (`jp-eye`) برای show/hide؛ `Escape` و کلیک بیرون برای بستن.
- `api(method, path, body, form)` helper با هدرهای token و JSON.
- `capture()`/`hasRule()`/`css()` — کپی‌کردن استایل‌های پنل برای مودال‌های خودش (کلاس‌های `css-*` پنل Chakra).
- خطایابی: اگر API خطا داد پیام فارسی/انگلیسی مناسب.

### `aizen.css` (87 خط) — skin داشبورد
- `@font-face` Vazirmatn (Regular/Medium/Bold) از `/assets/fonts/`.
- `--chakra-fonts-body/heading` → Vazirmatn.
- **طراحی محافظه‌کارانه:** فقط spacing, sizes, fonts, RTL را抛光 می‌کند؛ هیچ‌وقت feature پنل را پنهان یا جابه‌جا نمی‌کند.
- `overflow-x: clip` روی body (نه hidden — تا sticky header و دکمه‌ی «حمایت مالی» پین بمانند)؛ `-webkit-text-size-adjust: 100%`؛ scrollbar سفارشی بنفش (`#7c5cff88`).

### `sub.html` (1290 خط) — صفحه‌ی اشتراک کاربر (Jinja template)
- **RTL فارسی، dark theme، CSP سخت‌گیرانه** (`default-src 'self'`؛ `connect-src 'self'`؛ `form-action 'none'`)، `noindex, nofollow`، referrer same-origin.
- فونت Vazirmatn از `/assets/fonts/`.
- **داده از Jinja:** `<script id="aizen-data" type="application/json">` با `{{ user.username|tojson }}`, `status`, `used_traffic`, `data_limit`, `expire`, `data_limit_reset_strategy`, `online_at`, `on_hold_expire_duration`, `links`, `subscription_url`.
- Splash intro «SUPER AIZEN» با SVG شش‌ضلعی+برق؛ `sessionStorage.aiz-seen` یک‌بار.
- **JS داخلی (بدون وابستگی):**
  - `AizenTextBase(fa)` — dictionary فارسی/انگلیسی.
  - `AizenIcon(n)` — SVG path icons.
  - `AizenLat(s)` — تبدیل ارقام فارسی/عربی به لاتین.
  - `AizenEsc(s)` — escape کامل HTML.
  - `AizenModel(D, o)` — مدل داده: `size(b)`, `date(ts)`, `remark(link)`؛ `m.links` فیلتر با regex `^[a-z0-9+.-]+:\/\/\S`؛ `m.protos` (vless/vmess/trojan/…)؛ `m.nets` (ws/xhttp/tcp/…)؛ `m.routes` (Mirror → direct)؛ `m.rec` بهترین پیشنهاد؛ `m.plats` (android/ios/windows).
  - `AIZ_OPS` + `aizOp/aizRank` — فیلتر operationها با rank بر اساس remark.
  - `AizenCfgList(m, op)` — لیست configها با sort.
  - `AizenSerial`, `AizenSigil` — تولید نام سریال و نشان SVG.
  - `AizenApps(m, tab, fa)` — تب‌های اپلیکیشن per platform.
  - `AizenRender(D, o)` — رندر اصلی.
- عنوان: `__AIZEN_BRAND__` (placeholder که boot با `AIZEN_BRAND` عوض می‌کند).

### `donate.html` (910 خط) + `donate-config.js` (21 خط) — صفحه‌ی حمایت مالی
- **donate-config.js:** تنها جای آدرس‌ها. `AIZEN_DONATE = {brand, channel, intro, intro_en, coins[]}` — 6 ارز: BNB (BEP20)، Bitcoin (SegWit)، TRON (TRC20)، Gram (TON)، USDT (BEP20)، ETH (ERC20). هر کدام: id, name, symbol, network, standard, kind (evm|btc|tron|ton), color, address.
- **اعتبارسنجی checksum روی دستگاه (بدون اتصال خارجی):**
  - `AizenAddr` ماژول: `keccak256` پیاده‌سازی JS → `evm()` برای **EIP-55**؛ `btc()` و `tron()` با **Base58Check** (جدول G، sha256 داخلی JS)؛ `ton()` با **CRC16**.
  - `check(kind, a)` — آدرس با شبکه هم‌خوانی ندارد یا checksum غلط → **هرگز نمایش داده نمی‌شود**.
- **donate.html:** RTL، dark/light، `__T()` ترجمه‌ی فارسی→انگلیسی با map `__EN` بزرگ؛ `__L` از `?lang=` یا `localStorage.i18nextLng`.
  - `AizenQR` — **تولید QR با JS خودش** (بدون segno، بدون بیرون) — با ECC levels و Reed-Solomon.
  - **دستیار «AIZEN Care»** — chat داخلی صفحه (بدون API خارجی): شبکه‌ی درست هر ارز، آدرس، تطبیق آدرس کپی‌شده (محافظClipboard malware)، مراحل ارسال در Binance/Trust Wallet/MetaMask/صرافی ایرانی/OKX/Tonkeeper/Telegram Wallet، کارمزد و زمان، TxID، عیب‌یابی.
  - ابزارها: کپی آدرس / کپی نام شبکه / QR / «تطبیق آدرس» (paste & verify حرف‌به‌حرف) / مقایسه‌ی همه / «Memo لازم است؟» (هیچ‌کدام Memo ندارند).
  - `window.__jdFail` — fallback: اگر JS اصلی لود نشد، لیست ساده و امن آدرس‌ها با `AizenAddr.check`.
  - CSP: `default-src 'none'; script-src 'self' 'unsafe-inline'; img-src data:; connect-src 'none'` — **هیچ اتصال خارجی ندارد**.
- در Dockerfile نسخه‌های golden هم کپی می‌شوند (`donate.golden.html`, `donate-config.golden.js`) و `aizen_api.py` اگر nginx نتواند فایل بخواند از آن‌ها fallback می‌دهد (`DON_FILES`, `DONCFG_FILES`, `DON_FALLBACK`).

### `api-forward.inc` (14 خط) — nginx include برای API پنل
`proxy_http_version 1.1`, `Connection ""` (keepalive)، `X-Forwarded-Proto https`، `X-Forwarded-For`، buffering روشن، `client_max_body_size 1m`، `proxy_connect_timeout 2s`، `proxy_read_timeout 70s`، و سه هدر **X-Aizen-Remote / X-Aizen-Real / X-Aizen-XFF** که nginx بازنویسی می‌کند (IP واقعی visitor برای lock).

### `transport.inc` (13 خط) — nginx include برای مسیرهای telemetry
`access_log off`، buffering خاموش (هر دو طرف)، `proxy_socket_keepalive on`، `proxy_hide_header Server`، `proxy_intercept_errors on` (404 خالی هسته → صفحه‌ی سایت)، `client_max_body_size 0` (آپلود نامحدود)، `client_body_buffer_size 256k`، read/send timeout **1 روز**.

### `upgrade.inc` (12 خط) — nginx include برای WebSocket/HTTPUpgrade
`Upgrade`/`Connection $conn_up` (متغیر از nginx.tpl داخل bundle)، connect 5s، read/send **1 روز**، keepalive، `proxy_intercept_errors on`، buffering خاموش، `access_log off` (بدون disk write per connection = تأخیر کمتر).

### `README.md` / `TRAFFIC.md` — مستندات
README: معرفی، Railway، VPS، compose، management، جدول config، معماری. TRAFFIC.md: فلسفه‌ی traffic shaping در 5 stage (پایین‌تر).

### `.gitignore` / `.dockerignore` / `.gitattributes`
- ignore: `.env`, `*.sqlite3`, `__pycache__/`, `*.pyc`, `.git`
- dockerignore: `install.sh`, `README*.md`, `docker-compose.yml`, `.env`
- gitattributes: `* text=auto eol=lf`، `*.sh text eol=lf`

---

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