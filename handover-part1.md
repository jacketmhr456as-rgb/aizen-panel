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

