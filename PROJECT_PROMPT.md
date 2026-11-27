# PROMPT — Company MCP (پروژه‌ی کامل)

> منبع نیازمندی‌ها و تصمیم‌ها. قواعد رفتار تو در `AGENTS.md` است؛ هر دو را کامل بخوان.
> **مالک وقت کم دارد: هر چه اینجا «تأییدشده» یا «واگذارشده» است را دوباره نپرس.** فقط برای تصمیمِ واقعاً جدید بپرس.
> بخش‌های ۱ و ۲ = **حرف عینی مالک**. بخش ۳ = پیش‌فرض‌هایی که مالک به Claude سپرد («خودت متناسب با محدودیت‌ها تنظیم کن»). **چیزی از خودت ابداع نکن؛ مخصوصاً در طراحی UI (بخش ۵).**

## ۰. نحوه‌ی اجرا
**مرحله‌ی A — فقط مستندات (کد ننویس):** طبق زنجیره‌ی مالک `BRD → PRD → User Story → AC (Given/When/Then) → TD → ADR → Plan` را در `docs/` بساز. **فازبندی را خودت انجام بده:** فازها sequential، هر فاز به گام‌های کوچک `P<فاز>-S<شماره>`، هر گام = یک commit، همه‌ی گام‌ها توسط برنامه‌نویس **قابل‌پیگیری**. در پایان بایست و تأیید بگیر.
**مرحله‌ی B — پیاده‌سازی:** phase-by-phase؛ بعد از هر گام commit + لاگ؛ پایان هر فاز push + verifier.

## ۱. خواسته‌های مالک (عینی)
1. **Stack:** Python، FastAPI، SQLAlchemy، SQLite.
2. **فرانت:** فقط بخش ادمین. کاربر باید بتواند **login** کند و بتواند **فایل‌های جدید با توجه به نیاز سازمان اضافه کند**.
3. باید از **RAG** استفاده شود.
4. شرکت باید **MCP مخصوص هر بخش** داشته باشد: **حسابداری، منابع انسانی، مهندسی، قوانین کدنویسی، قوانین شرکت.** «همین موارد کافیه.»
5. **Dockerfile**، **audit log handler**، **ساخت admin user جدید**، و **CRUD برای هر داده‌ای که مدیر داخل بخش مدیریت می‌بیند.**
6. **معماری:** Clean Architecture.
7. **کد تمیز:** نام متغیر باید «چرایی استفاده» را برساند؛ نامی مثل `SD` **ممنوع** است.
8. **README کامل** باشد.
9. برای **هر تصمیمی که قبلاً با هم صحبت نکردیم** باید **سؤال بپرسی، دقیق چرایی را توضیح بدهی، تأیید بگیری، و ADR بنویسی.**
10. فرانت با **Nuxt.js**.
11. **Idempotency** حتماً هم در frontend هم در backend.
12. **API contract** رعایت شود.
13. **هیچ تغییری در یک بخش پروژه نباید در بخش‌های دیگر تغییر ایجاد کند — ممنوع.**
14. **همه‌ی گام‌ها قابل‌پیگیری توسط برنامه‌نویس، کوچک، و بعد از هر پیاده‌سازی commit ثبت شود.**
15. اولویت‌ها: **هزینه = توکن LLM** (باز کردن هر چت نباید کلی داده‌ی نامرتبط به LLM بفرستد)، **وابستگی کم برای شروع**، سرور **GPU ندارد (فقط CPU و RAM)**.

## ۲. تصمیم‌های تأییدشده در گفتگو
**دسترسی و نقش‌ها**
- **Admin:** یک نوع، «هر کسی که اضافه شد هر کاری بخواهد بکند». ریسک دسترسی کامل admin به داده‌ی حساس با **ADR و audit log پذیرفته شد.** هویت admin برای MCP مهم نیست.
- **برنامه‌نویس نباید به داده‌ی منابع انسانی (و بخش‌های غیرمجاز) دسترسی داشته باشد.**
- **Token برای MCP بر اساس کاربر** است، هر جا کاربر خواست استفاده کند؛ هر کاربر **چند token** می‌تواند داشته باشد؛ هر کاربر باید **مشخص** باشد و **معلوم باشد به چه بخش‌هایی دسترسی دارد.** token در پنل ساخته و ابطال می‌شود.
- موجودیت‌های **user، team، agent** در v1 هستند. agent با header **`X-Agent-Name`** خودش را اعلام می‌کند (فقط برای انتخاب قوانین).
- **خاموش/روشن بودن هر بخش** با scope token تعیین می‌شود (admin در پنل).

**طراحی MCP**
- **یک endpoint**؛ دسترسی و tool list فقط از روی token (برنامه‌نویس بدون دسترسی HR، آن tool را اصلاً نمی‌بیند).
- **یک tool جدا برای هر بخش مجاز** با نام مشخص و توضیح یک‌خطی «کی استفاده شود».
- **کیفیت تشخیص و انتخاب tool توسط مدل نباید افت کند.** معیار: مجموعه‌ی سؤال طلایی (~۳۰ سؤال) برای اندازه‌گیری دقت انتخاب tool؛ هر تغییر نام/توضیح باید از آن بگذرد.
- کمینه‌کردن توکن: خروجی کوتاه با سقف، فقط snippet.

**قوانین کدنویسی**
- ترتیب: **قوانین شرکت > team > user > agent.** سطح پایین‌تر **تا وقتی معتبر است که قوانین بالاتر را رعایت کند**؛ **سطوح بالاتر لازم نیست قوانین agent را بدانند.**
- تضاد: **override با key** + **هشدار تضاد معنایی هنگام ذخیره** (نه هر query).
- **سطح «شرکت» همان بخش «قوانین شرکت» است**؛ اگر **داده‌ی شرکت موجود نبود، سیستم باید راحت کار کند** (نتیجه‌ی خالی، نه خطا).

**RAG**
- **ChromaDB** (server mode، container جدا)، **یک server با یک collection برای هر بخش.**
- **Embedding محلی**؛ **مدل را مالک خودش در `.env` تعیین می‌کند** (متناسب با سرور). **همه‌ی تنظیمات اولیه‌ی لازم از `.env`.**
- **بدون reranker.** **Chunking متناسب با هر فرمت.** اسناد **مخلوط فارسی/انگلیسی.**
- **فقط فایل‌های قابل index** (بقیه نیاز نیست). **OCR مجاز است ولی برای هر فایل فقط یک بار.**
- **مجموعه‌ی eval برای کیفیت بازیابی** تأیید شد، **به شرط بدون بار/هزینه** (بدون LLM، دستی/CI).
- **صف ingestion:** روی SQLite (جدول job + worker) **بدون Redis/Celery در v1**، پشت یک port تا بعداً قابل‌تعویض با Redis باشد.
- نسخه‌بندی سند در v1: **نه**. فایل تکراری: **سند موجود برگردانده شود.**

**Audit log (تأییدشده)**
- دو log جدا: `admin_audit_log` (DB مرکزی، در همان transaction) و `mcp_access_log` (فایل SQLite جدا، غیرهمزمان).
- **متن سؤال agent ذخیره نشود.** هر دو **append-only** (استثنای CRUD تأییدشده؛ حذف فقط با job retention). **بدون hash chain در v1.**

**UI (تأییدشده)**
- **فارسی و RTL**، **هم تم تیره و هم روشن**، با رنگ‌های **`#0D1015`** و accent **`#F28C28`**.
- از **استایل PDF قالب سایت** (`MimCode-website-Template.pdf`) استفاده شود.
- طراحی **اختصاصی** باشد و **شبیه خروجی عمومیِ توسعه‌یافته با AI نباشد.**

**Idempotency:** هدر `Idempotency-Key`، TTL قابل‌تنظیم، و رفتار بخش ۳.

## ۳. تصمیم‌های واگذارشده به Claude (پیش‌فرض؛ تغییر فقط با ADR)
- **Modular monolith**؛ ماژول‌ها: `identity`، `access`، `knowledge`، `coding_rules`، `audit`، `idempotency`، `mcp_gateway` + `shared_kernel` کوچک و بدون منطق دامنه. چهار بخش اسنادی = **یک ماژول `knowledge` عمومی با داده و دسترسی جدا** (نه چهار کپی کد). مرزها با **import-linter**، بدون FK بین ماژول‌ها (فقط id)، جدول/migration/تست جدا برای هر ماژول، تست قرارداد روی هر چهار بخش اسنادی.
- Repository و Unit of Work پشت port؛ vector store، صف، embedding، parser هم پشت port. (مالک در Repository Pattern ضعف خودشناخته دارد → در TD با مثال و دلیل توضیح بده.)
- **نام tool‌ها:** `search_accounting`، `search_human_resources`، `search_engineering`، `search_company_rules`، `get_coding_rules` (فقط قوانین ادغام‌شده‌ی نهایی، با سقف حجم). tool اضافه برای expand در v1 نیست.
- جستجو: **hybrid** (dense + lexical، ترکیب RRF). جداسازی collection فقط از scope تأییدشده‌ی token و از یک نقطه‌ی واحد.
- ingestion: `queued → processing → indexed | failed`، retry با سقف، timeout، concurrency=1، idempotent با content hash، حذف idempotent. جدول `documents` **منبع حقیقت** است + فرمان `reconcile`. نام فایل کاربر مسیر دیسک نمی‌شود (ذخیره با hash).
- اثر انگشت مدل embedding کنار collection ذخیره شود؛ تعویض مدل بعد از index = خطای صریح در startup + فرمان re-index.
- **هشدار تضاد معنایی:** سرور LLM ندارد؛ پیاده‌سازی با **شباهت embedding محلی** («هم‌پوشانی احتمالی»). سطح company: ردیف ساختاریافته‌ی `level=company` که در بخش «قوانین شرکت» پنل مدیریت می‌شود.
- **Admin auth:** Argon2id، session سمت server در cookie `httpOnly` + `SameSite=Strict`، قفل تدریجی (env)، CSRF با SameSite + الزام header سفارشی + CORS بسته، همه از یک origin پشت reverse proxy. ساخت admin: CLI `create-admin` با password تعاملی.
- **MCP token:** ۲۵۶ بیت تصادفی، فقط hash، prefix، نمایش یک‌بار، انقضای اختیاری، آخرین استفاده. rate limit در حافظه‌ی process.
- **Idempotency:** `POST` بدون کلید → ۴۰۰ (استثنا: `login`، `logout`، `search-playground`)؛ همان کلید+همان درخواست → همان پاسخ؛ body متفاوت → ۴۲۲؛ در حال اجرا → ۴۰۹ + `Retry-After`. `PUT`/`DELETE` طبیعتاً idempotent، `PATCH` فقط مقدار مطلق. Frontend: یک composable واحد، UUID به‌ازای «یک نیت کاربر»، دکمه در حین ارسال غیرفعال.
- **API:** `/api/v1`؛ OpenAPI منبع حقیقت (commit می‌شود؛ drift در CI شکست)؛ `problem+json` (RFC 9457) با `code` پایدار؛ pagination `limit/offset+total`؛ client فرانت تولیدی (نوشتن دستی نوع ممنوع)؛ `schemathesis`؛ snapshot-test قرارداد tool‌های MCP؛ تغییر ناسازگار فقط `/api/v2`. منابع: auth، admins، teams، agents، developer-users، tokens، documents (+replace، reindex)، coding-rules، departments (read-only)، audit-logs، mcp-access-logs، search-playground، health (live/ready).
- **Docker:** multi-stage، non-root؛ **Compose** (نه Kubernetes): `proxy` (nginx)، `app`، `worker`، `chroma`؛ Compose در هر فاز فقط سرویس‌های همان فاز. health live/ready، لاگ JSON با `request_id`، backup/restore.
- **کیفیت:** `ruff`، `mypy`، `pytest`، `import-linter`، **pylint فقط `invalid-name` با حداقل طول ۳** (dev-only، برای اجبار قانون نام‌گذاری)، `pre-commit`، Conventional Commits.
- تست‌ها: معماری، دسترسی (برنامه‌نویس هرگز HR نبیند)، idempotency، قرارداد، eval بازیابی (Recall@k، MRR)، eval انتخاب tool. تست الکی ممنوع.

## ۴. فایل `.env`
`.env.example` کامل؛ `pydantic-settings`، fail-fast با نام متغیر، secret در لاگ نیاید؛ فقط گروه‌های ماژول‌های پیاده‌شده اجباری. پیش‌فرض‌ها پیشنهادی‌اند.
| متغیر | پیش‌فرض |
|---|---|
| `APP_ENVIRONMENT` / `APP_LOG_LEVEL` | `local` / `INFO` |
| `APP_HOST` / `APP_PORT` | `0.0.0.0` / `8000` |
| `DATA_DIRECTORY` | `./data` |
| `CORE_DATABASE_URL` | `sqlite+aiosqlite:///data/core.db` |
| `SESSION_COOKIE_SECURE` | `true` |
| `ADMIN_SESSION_LIFETIME_MINUTES` | `480` |
| `ADMIN_LOGIN_MAX_FAILED_ATTEMPTS` / `ADMIN_LOGIN_LOCKOUT_BASE_SECONDS` | `5` / `30` |
| `IDEMPOTENCY_KEY_TTL_HOURS` | `24` |
| `AUDIT_LOG_RETENTION_DAYS` | `365` |
| `VECTOR_STORE_HOST` / `VECTOR_STORE_PORT` | `chroma` / `8000` |
| `VECTOR_STORE_COLLECTION_NAME_PREFIX` | `company_mcp_` |
| `EMBEDDING_MODEL_NAME` | **بدون پیش‌فرض، اجباری (مالک تعیین می‌کند)** |
| `EMBEDDING_DEVICE` / `EMBEDDING_BATCH_SIZE` | `cpu` / `8` |
| `EMBEDDING_QUERY_CACHE_SIZE` | `256` |
| `SEARCH_CANDIDATE_COUNT` / `SEARCH_RRF_CONSTANT` | `20` / `60` |
| `OCR_ENABLED` / `OCR_LANGUAGES` | `true` / `fas+eng` |
| `UPLOAD_MAX_SIZE_MEGABYTES` | `25` |
| `INGESTION_WORKER_CONCURRENCY` | `1` |
| `INGESTION_MAX_RETRY_ATTEMPTS` / `INGESTION_JOB_TIMEOUT_SECONDS` | `3` / `600` |
| `INGESTION_JOB_POLL_INTERVAL_SECONDS` | `5` |
| `MCP_ACCESS_LOG_DATABASE_URL` | `sqlite+aiosqlite:///data/mcp_access.db` |
| `MCP_ACCESS_LOG_RECORD_QUERY_TEXT` | `false` |
| `MCP_RATE_LIMIT_REQUESTS_PER_MINUTE` | `60` |
| `MCP_SEARCH_RESULT_COUNT` / `MCP_SEARCH_SNIPPET_MAX_CHARACTERS` | `5` / `600` |
| `CODING_RULES_MAX_CHARACTERS` | `6000` |

## ۵. طراحی UI — فقط آنچه مالک گفته (چیزی ابداع نکن)
- داده‌ی طراحی مالک: **تم تیره و روشن، `#0D1015`، `#F28C28`، فارسی RTL، استایل PDF قالب، اختصاصی و غیر generic.** استایل را **از خود فایل PDF** استخراج کن (در `docs/assets/` قرار می‌گیرد).
- **`DESIGN.md` از قبل نوشته شده و در `docs/DESIGN.md` قرار می‌گیرد (وضعیت: پیش‌نویس مالک-تأییدنشده).** آن را کامل بخوان؛ تا مالک بخش ۱۷ آن را تأیید نکند هیچ کد UI ننویس. `docs/design-usage-guide.md` را بعد از تأیید، بر پایه‌ی `DESIGN.md` بنویس. چیزی خارج از `DESIGN.md` برای UI ابداع نکن؛ در تسک‌های UI همیشه اول هر دو فایل را کامل بخوان.
- صفحات: Login، Dashboard، Documents (آپلود + وضعیت ingestion)، Departments، Users/Teams/Agents/Tokens، Coding Rules، Admins، Audit Log، Search Playground. هر صفحه‌ی CRUD: loading/empty/error + idempotency.

## ۶. Spike های فنی (بدون سؤال از مالک؛ گزارش در `docs/spikes/` و ADR)
1. hybrid در Chroma self-hosted؛ اگر نبود: lexical جدا (مثلاً BM25) + RRF در کد.
2. Chroma حالت server در برابر embedded برای دو process (API و worker).
3. ابزار parse (کاندیدا: Docling، MarkItDown) و **کیفیت OCR فارسی** با فایل واقعی.
4. Alembic با migration جدا برای هر ماژول (branch label) یا یک history با پیشوند ماژول.
5. MCP Python SDK رسمی: ممکن بودن tool list متفاوت به‌ازای token (نسخه‌ی فعلی را از مستند بخوان).
6. embedding روی CPU: مقایسه‌ی سرعت/RAM مدل‌های چندزبانه؛ **فقط توصیه بده، انتخاب با مالک و `.env`.**
نتیجه را از اسناد/تست واقعی بگیر؛ از حافظه فرض نکن.

## ۷. فرآیند
مستندات را قبل از پیاده‌سازی بخوان؛ فقط طبق نیازمندی؛ تست الکی ننویس؛ الکی ویرایش نکن؛ template حذف نشود؛ گزارش‌ها فارسی؛ هر گام کوچک و یک commit (`type(scope): description [P<n>-S<nn>]`) + لاگ (چه/چرا/گام بعد) در `docs/progress/`.

## ۸. بدون داده
نبودن سند، قانون یا داده‌ی شرکت **هرگز** crash یا خطا نیست؛ نتیجه‌ی خالی با پیام روشن.

## ۹. تنها مواردی که ممکن است از مالک بپرسی
فقط تصمیم **واقعاً جدیدی** که در بخش‌های ۱ تا ۶ نیست (قالب سؤال در `AGENTS.md`). موارد زیر **پرسیده نمی‌شوند** (واگذارشده‌اند)، ولی در **گزارش مرحله‌ی A** برای اطلاع مالک آمده‌اند: هشدار تضاد با شباهت embedding (به‌جای LLM)، ذخیره‌ی سطح company، pylint برای نام‌گذاری، استثناهای Idempotency-Key.
