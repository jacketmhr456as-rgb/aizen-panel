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

