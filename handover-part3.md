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

