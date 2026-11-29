# TD — سند طراحی فنی (Company MCP)

| مورد | مقدار |
|---|---|
| نسخه | ۱٫۲ (همه‌ی ADRها نوشته و قطعی شدند — `docs/adr/`) |
| تاریخ | ۱۴۰۵/۰۹/۰۷ (2026-11-28) |
| وضعیت | **پیش‌نویس برای تأیید مالک** — پیش‌نیاز `ADR → Plan` |
| اسناد بالادست | `docs/BRD.md` (تأییدشده) · `docs/PRD.md` (۹۰ FR) · `docs/user-stories.md` (۹۰ داستان) · `docs/acceptance-criteria.md` (۳۰۹ AC) |
| دامنه | معماری ماژول‌ها و پورت‌ها، مدل داده، مدل خطا، مدل idempotency، پاسخ A1–A6 |
| قاعده‌ی اعداد | همه‌ی پارامترها قطعی شده‌اند: D1–D15 در `docs/adr/ADR-007-td-numeric-decisions.md` و تصمیم‌های فنی در ADR-002/003/004/005/006/008. هیچ پارامتر بازی در TD نمانده است. |

> این سند رفتار محصول را تغییر نمی‌دهد؛ فقط آن را به ساختار قابل‌پیاده‌سازی تبدیل می‌کند. هر تصمیم فنی که به تأیید مالک یا ADR نیاز دارد، با شناسه‌ی `ADR-xxx` علامت خورده است.

---

## ۱. اصول و مرزها

1. **Modular monolith** با هشت جزء: `identity`، `access`، `knowledge`، `coding_rules`، `audit`، `idempotency`، `mcp_gateway` و `shared_kernel`.
2. **Clean Architecture:** جهت وابستگی به سمت داخل است — `mcp_gateway`/`api` (لایه‌ی ورودی) → `use cases` هر ماژول → `domain` هر ماژول → `ports` → `adapters` (SQLAlchemy، Chroma، مدل embedding، فایل‌سیستم).
3. **بدون FK بین ماژول‌ها:** فقط شناسه (`admin_id`, `team_id`, `document_id`). مرز با `import-linter` اجرا می‌شود؛ هر ماژول جدول، migration و تست خودش را دارد (`BR-45`، `FR-OPS-09`).
4. **پورت برای هر وابستگی بیرونی:** Repository، Unit of Work، vector store، صف، embedding، parser، OCR، ساعت، تولید شناسه، هش رمز، هش token، rate limiter.
5. **یک نقطه‌ی تصمیم دسترسی:** فقط `access.ScopeResolver` scope را به مجموعه‌ی بخش‌های مجاز تبدیل می‌کند؛ `knowledge` هرگز scope را از ورودی خام نمی‌سازد (`AC-US-SRCH-02.2`).
6. **ابزار به‌جای جستجوی آزاد:** هر ابزار MCP یک بخش و یک scope دارد؛ ابزار غیرمجاز پیش از رسیدن به لایه‌ی دانش رد می‌شود (`AC-US-MCP-02.2`).
7. **نبود داده، خطا نیست:** مسیرهای جستجو/قوانین در نبود داده، نتیجه‌ی خالی با پیام برمی‌گردانند (`BRL-01`).
8. **همه‌ی متن‌های کاربر-facing فارسی** و در یک مکان متمرکز؛ لایه‌ی API فقط `code` پایدار و `message` فارسی می‌دهد (`FR-API-03`).

---

## ۲. نقشه‌ی ماژول‌ها

| ماژول | مسئولیت | موجودیت‌ها | ذخیره‌گاه | وابستگی مجاز به |
|---|---|---|---|---|
| `shared_kernel` | انواع مشترک بدون منطق دامنه: `RequestId`، `Section`، `Level`، `Pagination`، `Clock`، `DomainError`، canonical JSON | — | — | — |
| `identity` | ادمین، هش رمز (Argon2id)، نشست، قفل ورود، CLI `create-admin` | `admins`، `admin_sessions` | core DB | shared_kernel |
| `access` | کاربر توسعه‌دهنده، تیم، agent، token، scope، حل scope | `developer_users`، `teams`، `agents`، `mcp_tokens`، `mcp_token_scopes` | core DB | shared_kernel |
| `knowledge` | بخش‌ها (seed)، اسناد، صف پردازش، استخراج/OCR، chunking، embedding، جستجوی hybrid، reconcile | `departments`، `documents`، `ingestion_jobs`، `chunk_lexical` + FTS5 (ADR-002) | core DB + Chroma + فایل | shared_kernel، `audit` (پورت) |
| `coding_rules` | CRUD قوانین چهارسطحی، ادغام، هشدار هم‌پوشانی | `coding_rules`، `coding_rule_embeddings` | core DB + Chroma (collection هم‌پوشانی) | shared_kernel، `audit` (پورت) |
| `audit` | `admin_audit_log` تراکنشی، `mcp_access_log` غیرهمزمان، retention، پرس‌وجوی لاگ | `admin_audit_log` (core DB)، `mcp_access_log` (DB جدا) | core DB + access-log DB | shared_kernel |
| `idempotency` | ذخیره و بازپخش پاسخ، اثر انگشت، TTL، پاک‌سازی | `idempotency_records` | core DB | shared_kernel |
| `mcp_gateway` | endpoint MCP، رجیستری پنج ابزار، احراز token، rate limit، فراخوانی ابزارها | — (فقط خواندن از access) | — | `access`، `knowledge`، `coding_rules`، `audit`، shared_kernel |
| `api` (پنل) | مسیرهای `/api/v1`، لایه‌ی HTTP، نگاشت خطا، `problem+json` | — | — | همه‌ی ماژول‌ها |

**چرا `knowledge` یکی است و چهار نسخه ندارد:** چهار بخش اسنادی رفتار یکسان دارند و فقط `department` و collection متفاوت است؛ کپی چهارگانه، چهار نقطه‌ی باگ و چهار برابر تست می‌سازد (`BR-07`). `coding_rules` جدا است چون موجودیت، منطق ادغام و خروجی آن با دانش تفاوت بنیادی دارد.

**چرا `mcp_gateway` جدا از `knowledge` است:** gateway مسئول احراز، فهرست ابزار و محدودیت نرخ است؛ دانش مسئول بازیابی. جدا بودن باعث می‌شود تغییر در پروتکل MCP به منطق دانش نفوذ نکند (`ADR-004`).

---

## ۳. قواعد وابستگی (اجرای مرزها)

```text
api ──────────────► identity, access, knowledge, coding_rules, audit, idempotency
mcp_gateway ──────► access, knowledge, coding_rules, audit
knowledge ────────► shared_kernel, audit(port)
coding_rules ─────► shared_kernel, audit(port)
access ───────────► shared_kernel
identity ─────────► shared_kernel
audit ◄──────────── (فقط از طریق پورت AuditWriter، بدون import معکوس)
idempotency ──────► shared_kernel
shared_kernel ────► (هیچ‌چیز)
```

قراردادهای `import-linter` (در `pyproject.toml`):

- `forbidden`: هر ماژول دامنه به `adapters` یا `fastapi`/`sqlalchemy` ایمپورت نداشته باشد.
- `layers`: `api/mcp_gateway` → `application` → `domain` → `shared_kernel`.
- `independence`: `knowledge` و `coding_rules` به هم ایمپورت نکنند؛ `knowledge` به `access` ایمپورت نکند (scope به‌صورت `AllowedSections` پاس داده می‌شود).
- `forbidden`: `audit` به هیچ ماژول دامنه‌ای ایمپورت نکند (جلوگیری از حلقه).

**پیامد عملی:** اگر روزی لازم شد `knowledge` بداند کاربر چه تیمی دارد، این کار در `api`/`mcp_gateway` انجام و نتیجه به‌صورت مقدار (`SectionSet`، `RuleContext`) پاس داده می‌شود — نه با ایمپورت مستقیم.

---

## ۴. پورت‌ها

### ۴٫۱ فهرست پورت‌ها

| پورت | مسئولیت | آداپتر پیشنهادی | چرا پورت |
|---|---|---|---|
| `UnitOfWork` | مرز تراکنش، commit/rollback، دسترسی به repositoryها | SQLAlchemy async + aiosqlite | تست use case بدون DB واقعی |
| `AdminRepository` / `SessionStore` | CRUD ادمین، نشست | SQLAlchemy | جداسازی identity |
| `DeveloperUserRepository` / `TeamRepository` / `AgentRepository` | CRUD هویت‌ها | SQLAlchemy | همان |
| `TokenRepository` | token، scope، آخرین استفاده | SQLAlchemy | جلوگیری از پخش hash در کد |
| `ScopeResolver` | token → `SectionSet` | access | **تنها نقطه‌ی تصمیم دسترسی** |
| `DocumentRepository` | سند، فیلتر بخش/وضعیت، صفحه‌بندی | SQLAlchemy | منبع حقیقت وضعیت |
| `IngestionJobRepository` | صف job، قفل، تلاش، timeout | SQLite (جدول job) | تعویض با Redis بعداً بدون تغییر دامنه |
| `JobQueue` | enqueue/claim/complete/fail | SQLite polling | همان |
| `TextExtractor` | فرمت → متن + متادیتای صفحه/بخش | Docling/MarkItDown (spike ۳) | تعویض parser |
| `OcrEngine` | تصویر/PDF اسکن‌شده → متن | Tesseract (spike ۳) | تعویض OCR |
| `Chunker` | متن → chunk بر اساس فرمت | کد داخلی | تنظیم‌پذیر per-format |
| `EmbeddingProvider` | متن → بردار + اثر انگشت مدل | sentence-transformers (محلی، CPU) | انتخاب مدل با `.env` |
| `VectorStore` | upsert/delete/query، collection به‌ازای بخش | Chroma server | تعویض با گزینه‌ی دیگر |
| `LexicalIndex` | ایندکس واژگانی برای hybrid | FTS5 یا Chroma native (spike ۱) | پشتیبانی از fallback |
| `Reconciler` | هم‌ترازی DB و collection | کد داخلی | فرمان `reconcile` |
| `CodingRuleRepository` | قوانین چهارسطحی | SQLAlchemy | — |
| `ConflictDetector` | شباهت embedding بین قوانین | `VectorStore` (collection جدا) | بدون LLM |
| `AuditWriter` | نوشتن در همان تراکنش | `audit` | تضمین شکست عملیات با شکست audit |
| `AccessLogWriter` | نوشتن غیرهمزمان در DB جدا | صف در حافظه + task | پاسخ MCP را نبندد |
| `IdempotencyStore` | claim/replay/complete | `idempotency` | — |
| `RateLimiter` | سقف درخواست هر token در حافظه‌ی process | کد داخلی | سادگی v1 |
| `PasswordHasher` / `TokenGenerator` | Argon2id، ۲۵۶ بیت تصادفی | argon2-cffi، secrets | تست‌پذیری |
| `Clock` | زمان تزریق‌شده (UTC) | `datetime.now(timezone.utc)` | تست TTL و retention |

### ۴٫۲ نمونه‌ی قرارداد (مفهومی)

```python
class VectorStore(Protocol):
    async def ensure_collection(self, section: Section, model_fingerprint: str) -> None: ...
    async def upsert(self, section: Section, chunks: Sequence[Chunk]) -> None: ...
    async def delete_document(self, section: Section, document_id: DocumentId) -> None: ...
    async def query(self, section: Section, embedding: Vector, limit: int) -> list[ChunkHit]: ...

class ScopeResolver(Protocol):
    async def sections_for(self, token: TokenValue) -> SectionSet: ...   # تنها منبع مجاز
```

**چرا Repository/UoW پشت port (پاسخ به ضعف شناخته‌شده‌ی مالک در Repository Pattern):** repository جای «کپسوله‌کردن SQL» نیست؛ قراردادِ **زبان دامنه** است. مثلاً `documents.by_section(section, status=None, page=...)` به‌جای `session.execute(select(Document).where(...))` در use case. سود واقعی سه چیز است: (۱) تست use case بدون DB، (۲) یک‌جا بودن قواعد query (مثلاً همیشه فیلتر `department`)، (۳) امکان تعویض SQLite با Postgres بدون دست‌زدن به دامنه. UoW برای این است که «commit کی؟» یک تصمیم لایه‌ی application باشد، نه پراکنده در repositoryها.

---

## ۵. جریان‌های کلیدی

### ۵٫۱ آپلود سند

```text
POST /api/v1/documents (multipart, Idempotency-Key)
  api: اعتبارسنجی نقش/اندازه/فرمت → IdempotencyStore.claim
  knowledge.use_case.UploadDocument:
    hash محتوا → DocumentRepository.find_by(department, hash)
      اگر موجود: برگرداندن سند موجود (بدون job جدید)      ← AC-US-DOC-02
    ذخیره‌ی فایل با نام hash در DATA_DIRECTORY
    Documents.insert(status=queued) + AuditWriter.record(...)  ← یک تراکنش
    JobQueue.enqueue(document_id)
  api: IdempotencyStore.complete(status, body) → 201
worker: claim → processing → (extract/OCR/چانک/embed/upsert) → indexed | failed
```

### ۵٫۲ جستجو (پنل و MCP)

```text
token → ScopeResolver.sections_for → SectionSet
  اگر section درخواستی ∉ SectionSet → 403 FORBIDDEN (بدون هیچ خواندن از collection)
  dense: EmbeddingProvider.embed(query) → VectorStore.query(section, limit=SEARCH_CANDIDATE_COUNT)
  lexical: LexicalIndex.query(section, query, limit=SEARCH_CANDIDATE_COUNT)
  RRF: score = Σ 1/(SEARCH_RRF_CONSTANT + rank_i)   → top-k نهایی
  trim: حداکثر MCP_SEARCH_RESULT_COUNT و هر snippet ≤ MCP_SEARCH_SNIPPET_MAX_CHARACTERS
```

### ۵٫۳ فراخوانی ابزار MCP

```text
POST /mcp (token در Authorization)
  RateLimiter.check(token) → 429 + Retry-After
  sections = ScopeResolver.sections (یک‌بار، کش کوتاه در حافظه‌ی درخواست)
  tools = registry.filter(sections)                       ← AC-US-MCP-02.1
  call(tool,args): اگر tool.scope ∉ sections → 403        ← AC-US-MCP-02.2
  نتیجه‌ی کمینه → AccessLogWriter.enqueue(...)  (بدون متن سؤال)
```

### ۵٫۴ قوانین کدنویسی

```text
get_coding_rules(token, X-Agent-Name?)
  context = RuleContext(team_ids, user_id, agent_name یا None)
  rules = CodingRuleRepository.by_context(context)  # همه‌ی سطوح مربوطه
  merged = merge(rules)                            # بخش ۱۳
  output = truncate(merged, CODING_RULES_MAX_CHARACTERS)
```

---

## ۶. تصمیم‌های زیرساخت

| موضوع | تصمیم | دلیل | وضعیت |
|---|---|---|---|
| DB مرکزی | SQLite + `aiosqlite`، WAL، `busy_timeout` | الزام مالک (§۱٫۱)، یک نویسنده‌ی کم‌بار | تأییدشده در PROJECT_PROMPT |
| DB لاگ دسترسی | SQLite جدا (`MCP_ACCESS_LOG_DATABASE_URL`) | جلوگیری از رقابت نوشتن با تراکنش‌های اصلی (`BR-37`) | تأییدشده |
| vector store | Chroma در حالت server، container جدا، یک collection به‌ازای بخش | الزام مالک (§۲) + دو process (API و worker) | تأییدشده |
| صف | جدول job در SQLite + worker polling، پشت `JobQueue` | بدون Redis/Celery در v1 (`NFR-03`) | تأییدشده |
| migration | Alembic با **branch label به‌ازای ماژول** | جدایی migration هر ماژول (`NFR-05`) | **قطعی** — `ADR-006` |
| lexical | **FTS5 در SQLite** + RRF در کد؛ بدون hybrid بومی Chroma | کنترل نرمال‌سازی فارسی، قطعیت، بدون سرویس اضافه | **قطعی** — `ADR-002` |
| استقرار | Compose: `proxy`، `app`، `worker`، `chroma` | الزام مالک (§۳) | تأییدشده |
| زمان | همه‌جا UTC ذخیره، تبدیل فقط در UI | `DESIGN.md` §۳ | تأییدشده |

### ۶٫۱ SQLite: تنظیمات لازم

- `PRAGMA journal_mode=WAL` برای خواندن هم‌زمان با نوشتن.
- `PRAGMA busy_timeout` از `SQLITE_BUSY_TIMEOUT_MS=5000` (ADR-007 D9) — ۵ ثانیه تحمل پیش از خطای قفل.
- `PRAGMA foreign_keys=ON` — FK فقط **درون** یک ماژول مجاز است.
- `INGESTION_WORKER_CONCURRENCY=1` یعنی writer دانش تکی است؛ API نوشتن‌های کوتاه دارد.
- هر تراکنش کوتاه؛ هیچ تراکنشی در طول فراخوانی مدل embedding باز نمی‌ماند.

### ۶٫۲ محدودیت‌های شناخته‌شده

| محدودیت | اثر | کاهش ریسک |
|---|---|---|
| یک نویسنده در SQLite | صف و API می‌توانند روی نوشتن رقابت کنند | تراکنش کوتاه، WAL، busy_timeout، جدایی DB لاگ دسترسی |
| rate limit در حافظه | با چند instance دقیق نیست | v1 تک‌نمونه؛ پورت `RateLimiter` برای تعویض |
| Chroma server تک‌نمونه | نقطه‌ی شکست | health/ready، backup، restart policy |
| embedding روی CPU | تأخیر بالاتر در بار زیاد | کش پرس‌وجو، batch، مدل قطعی ADR-008 و بودجه‌ی RAM سنجیده‌شده |
---

## ۷. مدل داده

> همه‌ی جدول‌ها UTC، شناسه‌ها `UUIDv7` (رشته، مرتب بر زمان) و متن‌ها `TEXT`. هیچ FK بین ماژول‌ها نیست؛ FK درون ماژول مجاز است. نام‌گذاری ستون‌ها «چرایی» را می‌رساند (`BRL-13`).

### ۷٫۱ `identity`

```sql
admins(
  id TEXT PRIMARY KEY,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,          -- Argon2id، پارامترها در TD/ADR
  is_active INTEGER NOT NULL DEFAULT 1,
  failed_attempt_count INTEGER NOT NULL DEFAULT 0,
  locked_until TEXT,                    -- UTC، NULL = بدون قفل
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
)

admin_sessions(
  id TEXT PRIMARY KEY,
  admin_id TEXT NOT NULL REFERENCES admins(id),
  token_hash TEXT NOT NULL UNIQUE,      -- هش نشست؛ مقدار خام فقط در کوکی
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  revoked_at TEXT
)
```

### ۷٫۲ `access`

```sql
teams(id TEXT PK, name TEXT NOT NULL UNIQUE, description TEXT, created_at TEXT)
developer_users(id TEXT PK, display_name TEXT NOT NULL, external_ref TEXT UNIQUE, team_id TEXT, is_active INTEGER, created_at TEXT)
agents(id TEXT PK, name TEXT NOT NULL, description TEXT, created_at TEXT,
       name_key TEXT NOT NULL UNIQUE)          -- casefold(trim(name))؛ کلید تطبیق هدر (ADR-007 D5)

mcp_tokens(
  id TEXT PK, developer_user_id TEXT NOT NULL,
  token_prefix TEXT NOT NULL,           -- نمایش در UI، یکتا نیست ولی قابل جستجو
  token_hash TEXT NOT NULL UNIQUE,      -- SHA-256 مقدار کامل
  created_at TEXT NOT NULL, expires_at TEXT, revoked_at TEXT, last_used_at TEXT
)

mcp_token_scopes(token_id TEXT REFERENCES mcp_tokens(id), section TEXT NOT NULL,
                 PRIMARY KEY(token_id, section))   -- section ∈ ۵ مقدار مجاز
```

**چرا scope در جدول جدا و نه JSON:** پرس‌وجوی «چه tokenهایی به HR دسترسی دارند» و اعتبارسنجی مقدار مجاز با `CHECK` ساده‌تر است و تغییر scope یک INSERT/DELETE اتمیک است.

**چرا `token_hash` یکتا:** جلوگیری از ذخیره‌ی دوباره‌ی یک مقدار و تشخیص تصادم ولو غیرمحتمل.

### ۷٫۳ `knowledge`

```sql
departments(section TEXT PRIMARY KEY, title_fa TEXT NOT NULL, sort_order INTEGER NOT NULL)  -- seed ثابت ۵ ردیف

documents(
  id TEXT PK,
  section TEXT NOT NULL,                          -- accounting | human_resources | engineering | company_rules
  original_filename TEXT NOT NULL,                -- فقط متادیتا، هرگز مسیر دیسک
  content_hash TEXT NOT NULL,                     -- SHA-256 محتوا
  stored_path TEXT NOT NULL,                      -- data/files/<hash>.<ext>
  extracted_text_path TEXT,                       -- data/extracted/<hash>.txt
  ocr_applied INTEGER NOT NULL DEFAULT 0,         -- «OCR فقط یک‌بار» ← AC-US-ING-03
  media_type TEXT NOT NULL, size_bytes INTEGER NOT NULL,
  status TEXT NOT NULL,                           -- queued | processing | indexed | failed
  chunk_count INTEGER NOT NULL DEFAULT 0,
  tags_json TEXT NOT NULL DEFAULT '[]',
  last_error TEXT,
  indexed_at TEXT, created_by_admin_id TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  UNIQUE(section, content_hash)                   -- تصمیم A1
)
CREATE INDEX documents_by_section_status ON documents(section, status, created_at DESC);

ingestion_jobs(
  id TEXT PK, document_id TEXT NOT NULL REFERENCES documents(id),
  state TEXT NOT NULL,                            -- queued | processing | succeeded | failed | timed_out
  attempt_count INTEGER NOT NULL DEFAULT 0,
  lease_expires_at TEXT,                          -- قفل worker برای جلوگیری از پردازش دوم
  last_error TEXT, created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT
)
CREATE INDEX ingestion_jobs_pending ON ingestion_jobs(state, created_at);

-- اثر انگشت مدل به‌ازای هر collection؛ منبع تصمیم EMBEDDING_MODEL_MISMATCH
collection_registry(
  section TEXT PRIMARY KEY,
  model_fingerprint TEXT NOT NULL,
  vector_dimension INTEGER NOT NULL,
  updated_at TEXT NOT NULL
)

-- ایندکس واژگانی hybrid؛ هم‌تراز با حذف سند (ADR-002)
chunk_lexical(
  chunk_id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id),
  section TEXT NOT NULL, body_normalized TEXT NOT NULL
)
CREATE VIRTUAL TABLE chunk_lexical_fts USING fts5(
  body_normalized, content='chunk_lexical', content_rowid='rowid',
  tokenize="unicode61 remove_diacritics 2")
```

**چرا `documents.status` منبع حقیقت است و job جدا:** job تاریخچه‌ی تلاش است، وضعیت جاری سند باید یک‌جا و ساده باشد (`NFR-13`). disagreement با `reconcile` رفع می‌شود.

**چرا `ocr_applied` روی سند ذخیره می‌شود:** تنها راه اثبات «OCR یک‌بار» در reindex بدون فراخوانی دوباره (`BRL-08`).

### ۷٫۴ `coding_rules`

```sql
coding_rules(
  id TEXT PK,
  level TEXT NOT NULL,                 -- company | team | user | agent
  team_id TEXT, developer_user_id TEXT, agent_name TEXT,   -- بر اساس سطح، فقط یکی پر است
  rule_key TEXT NOT NULL,              -- کلید override
  title TEXT NOT NULL, body TEXT NOT NULL,
  created_by_admin_id TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  CHECK ( (level='company' AND team_id IS NULL AND developer_user_id IS NULL AND agent_name IS NULL)
       OR (level='team'    AND team_id IS NOT NULL)
       OR (level='user'    AND developer_user_id IS NOT NULL)
       OR (level='agent'   AND agent_name IS NOT NULL) )
)
CREATE UNIQUE INDEX coding_rules_unique_key
  ON coding_rules(level, rule_key, COALESCE(team_id,''), COALESCE(developer_user_id,''), COALESCE(agent_name,''));

coding_rule_embeddings(rule_id TEXT PRIMARY KEY REFERENCES coding_rules(id),
  model_fingerprint TEXT NOT NULL, vector BLOB NOT NULL, updated_at TEXT NOT NULL)
```

**چرا `CHECK` سطح‌ها:** جلوگیری از ردیف «team بدون team_id» که در merge بی‌معناست (`AC-US-RULE-01.4`).

**چرا embedding قوانین در جدول و نه Chroma اصلی:** این بردارها برای هشدار هم‌پوشانی هنگام ذخیره‌اند، نه برای جستجوی کاربر؛ نگه‌داشتنشان در DB مرکزی، هم‌ترازی با حذف قانون را تضمین می‌کند (`BR-19`). تعداد قوانین کوچک است.

### ۷٫۵ `audit`

```sql
-- core DB (تراکنشی)
admin_audit_log(
  id TEXT PK, occurred_at TEXT NOT NULL, admin_id TEXT NOT NULL,
  action TEXT NOT NULL,                -- مثلاً document.replace، token.scope.update
  entity_type TEXT NOT NULL, entity_id TEXT,
  changed_fields_json TEXT,            -- فقط فیلدهای تغییرکرده و مقادیر غیرحساس
  request_id TEXT NOT NULL,
  actor_context TEXT                   -- مسیر/متد خلاصه؛ بدون secret
)
CREATE INDEX admin_audit_by_time ON admin_audit_log(occurred_at DESC);
CREATE INDEX admin_audit_by_entity ON admin_audit_log(entity_type, entity_id);

-- access-log DB (جدا، غیرهمزمان)
mcp_access_log(
  id TEXT PK, occurred_at TEXT NOT NULL, token_id TEXT NOT NULL, tool TEXT NOT NULL,
  section TEXT, result_count INTEGER, latency_ms INTEGER, status_code INTEGER,
  agent_name TEXT, request_id TEXT NOT NULL, error_code TEXT
)
```

**چرا `changed_fields_json` به‌جای snapshot کامل:** DiffView فقط تغییرها را می‌خواهد (`FR-AUD-03`)؛ snapshot کامل، حجم و سطح نشت را بالا می‌برد.

### ۷٫۶ `idempotency`

```sql
idempotency_records(
  scope_key TEXT NOT NULL,              -- مثلاً "POST /api/v1/documents"
  idempotency_key TEXT NOT NULL,
  request_fingerprint TEXT NOT NULL,    -- SHA-256 canonical JSON
  state TEXT NOT NULL,                  -- in_progress | completed
  response_status INTEGER,
  response_body TEXT,                   -- JSON فشرده؛ سقف ذخیره (بخش ۱۰)
  created_at TEXT NOT NULL, completed_at TEXT, expires_at TEXT NOT NULL,
  PRIMARY KEY(scope_key, idempotency_key)
)
CREATE INDEX idempotency_expiry ON idempotency_records(expires_at);
```

**چرا `scope_key`:** یک کلید در آپلود نباید پاسخ ساخت token را بازپخش کند؛ کلید به مسیر و متد گره می‌خورد (`AC-US-IDEM-05.1`).

---

## ۸. مهاجرت‌ها

- Alembic با **branch label به‌ازای ماژول** روی یک DB (پیشنهاد TD، `ADR-006`): `identity`، `access`، `knowledge`، `coding_rules`، `audit`، `idempotency`.
- هر branch فقط جدول‌های ماژول خودش را می‌شناسد؛ ترتیب اعمال در `upgrade` سراسری با `depends_on` صریح تعیین می‌شود.
- **ممنوع:** migration یک ماژول که جدول ماژول دیگر را تغییر دهد یا FK بین‌ماژولی بسازد.
- آزمون: `alembic upgrade head` از DB خالی و سپس `downgrade -1`/`upgrade` برای هر branch؛ تست معماری وجود FK بین‌ماژولی را رد می‌کند (`AC-US-OPS-09.2`).

---

## ۹. مدل خطا

### ۹٫۱ سلسله‌مراتب

```text
AppError(code, http_status, message_fa, details?)
├── ValidationError          → 400 VALIDATION_ERROR
├── UnauthenticatedError     → 401 UNAUTHENTICATED | TOKEN_EXPIRED
├── ForbiddenError           → 403 FORBIDDEN
├── NotFoundError            → 404 NOT_FOUND
├── ConflictError            → 409 CONFLICT
├── IdempotencyRequired      → 400 IDEMPOTENCY_KEY_REQUIRED
├── IdempotencyInProgress    → 409 IDEMPOTENCY_REQUEST_IN_PROGRESS (+Retry-After)
├── IdempotencyMismatch      → 422 IDEMPOTENCY_KEY_REUSED_WITH_DIFFERENT_PAYLOAD
├── PayloadTooLarge          → 413 PAYLOAD_TOO_LARGE
├── UnsupportedFileType      → 415 UNSUPPORTED_FILE_TYPE
├── RateLimited              → 429 RATE_LIMITED (+Retry-After)
├── EmbeddingModelMismatch   → 503 EMBEDDING_MODEL_MISMATCH
└── InternalError            → 500 INTERNAL_ERROR
```

- هر خطا `code` پایدار دارد؛ `code` هرگز به متن فارسی وابسته نیست (`FR-API-03`).
- استثناهای ناشناخته به `INTERNAL_ERROR` نگاشت می‌شوند؛ stack trace فقط در لاگ، هرگز در پاسخ (`AC-US-OPS-04.3`).
- `details` ساختار ثابت دارد: `{"fields": [{"name","code","message"}]}` برای اعتبارسنجی و `{"retry_after_seconds": n}` برای ۴۲۹/۴۰۹.

### ۹٫۲ نگاشت پاسخ

```json
{
  "type": "https://company-mcp.local/problems/validation-error",
  "title": "درخواست نامعتبر است",
  "status": 400,
  "detail": "مقدار فیلد نامعتبر است.",
  "code": "VALIDATION_ERROR",
  "request_id": "01J...",
  "errors": [{"field": "rule_key", "code": "REQUIRED", "message": "کلید قانون الزامی است."}]
}
```

- `type` **پیشنهاد TD** است (URI داخلی ثابت) و نیاز به تأیید مالک ندارد چون بخشی از قرارداد عمومی نیست؛ اما در OpenAPI ثبت می‌شود.
- پیام‌ها از فایل واحد `messages/fa` می‌آیند؛ لایه‌ی API فقط کلید پیام می‌دهد.
- ۴۰۱ روی مسیرهای پنل: هدایت به Login؛ روی MCP: بدنه‌ی `problem+json` با کد.

### ۹٫۳ مرزهای خطا

| لایه | مسئول |
|---|---|
| domain | `AppError` با کد دامنه‌ای؛ بدون آگاهی از HTTP |
| application | ترجمه‌ی خطای پورت‌ها (مثلاً `StorageUnavailable`) به کد پایدار |
| api/gateway | نگاشت به status و ساخت `problem+json`؛ افزودن `request_id` |

---

## ۱۰. مدل idempotency

### ۱۰٫۱ چرخه‌ی عمر

```text
درخواست POST با Idempotency-Key
  ① claim (تراکنش کوتاه، commit فوری):
     INSERT (scope_key, key, fingerprint, state=in_progress, expires_at=now+TTL)
       • تصادم PK:
           fingerprint برابر  → اگر state=completed → بازپخش پاسخ
                               → اگر state=in_progress → 409 + Retry-After
           fingerprint متفاوت → 422
  ② اجرای use case — همان تراکنش باز می‌ماند (بدون commit زودهنگام)
  ③ complete — داخل همان تراکنش عملیات:
     نوشتن‌های دامنه + UPDATE state=completed, response_status, response_body, completed_at
     با یک commit نهایی می‌شوند
```

**چرا claim در تراکنش جدا و commit فوری:** اگر claim با تراکنش عملیات یکی شود، درخواست دوم تا پایان اول، تصادمی نمی‌بیند و هر دو اجرا می‌شوند (`AC-US-IDEM-04.1`).

**چرا `complete` داخل تراکنش عملیات است (ADR-007 D6):** اگر جدا باشد، process می‌تواند پس از commit داده و پیش از ثبت پاسخ بمیرد؛ آن‌گاه رکورد `in_progress` می‌ماند و آزادسازی آن، retry را به اجرای دوباره‌ی عملیات می‌رساند. با یکی‌بودن، هیچ داده‌ای بدون رکورد `completed` وجود ندارد.

**چرا `in_progress` بدون timeout خطرناک است:** اگر process در ② بمیرد، کلید تا ابد ۴۰۹ می‌دهد. janitor هر ۳۰ ثانیه (`IDEMPOTENCY_STALE_SWEEP_INTERVAL_SECONDS`) رکوردهای `in_progress` با سن > `IDEMPOTENCY_IN_PROGRESS_TIMEOUT_SECONDS=120` را **حذف** می‌کند — حذف امن است چون داده‌ای commit نشده. هر رخداد در لاگ شمرده می‌شود تا crash دیده شود. سقف ۱۲۰ ثانیه هیچ ارتباطی با `INGESTION_JOB_TIMEOUT_SECONDS` ندارد، چون آپلود پس از enqueue پاسخ می‌دهد.

### ۱۰٫۲ اثر انگشت (پاسخ A3)

```text
fingerprint = SHA256( canonical_json({
    "method": "POST",
    "route": "/api/v1/documents",
    "body": <JSON کانونیکال بدنه، برای multipart: hash فایل + نام فیلدها>
}) )
```

- `canonical_json`: کلیدها مرتب، بدون فاصله، `ensure_ascii=false`، کلیدهای `null` **حذف نمی‌شوند** (null معنادار است).
- آرایه‌ها ترتیب‌محور می‌مانند (ترتیب scopeها در token معنا دارد)؛ فقط `tags` که مجموعه است، مرتب می‌شود.
- برای multipart: fingerprint از `content_hash` فایل + فیلدهای متنی ساخته می‌شود تا آپلود دوباره‌ی همان فایل با همان کلید، بازپخش شود.

### ۱۰٫۳ بازپخش پاسخ

- پاسخ ذخیره‌شده: `status` + `body` (JSON) + هدرهای برگشتی محدود (`Location`، `ETag`).
- سقف ذخیره‌ی بدنه: `IDEMPOTENCY_RESPONSE_MAX_BYTES=65536` (ADR-007 D7)؛ پاسخی بزرگ‌تر: ذخیره نمی‌شود و تکرار با همان کلید `409 + Retry-After` می‌گیرد تا TTL بگذرد (به‌جای بازپخش ناقص).
- `Retry-After` برای ۴۰۹: `IDEMPOTENCY_RETRY_AFTER_SECONDS=2` (ADR-007 D8).
- `Idempotency-Key` نامعتبر (خالی، > ۲۵۵ کاراکتر، غیر ASCII قابل‌چاپ): ۴۰۰ (`AC-US-IDEM-01.3`).

### ۱۰٫۴ پاک‌سازی

- job سبک هر `IDEMPOTENCY_CLEANUP_INTERVAL_SECONDS=3600` رکوردهای `expires_at < now` را حذف می‌کند (TTL از `IDEMPOTENCY_KEY_TTL_HOURS`) — ADR-007 D13.
- حذف با همان اصل «بدون حذف داده‌ی معتبر»: فقط منقضی‌ها.

### ۱۰٫۵ قرارداد فرانت

- composable واحد `useIdempotentRequest`؛ کلید `crypto.randomUUID()` به‌ازای «یک نیت کاربر».
- کلید در state فرم نگه داشته می‌شود؛ پس از موفقیت یا تغییر داده پس از خطا، کلید جدید.
- در حالت `pending` دکمه غیرفعال و متن «در حال ارسال…».
- ۴۰۹: پیام فارسی + تلاش خودکار با **همان** کلید؛ ۳ تلاش با backoff ۲/۴/۸ ثانیه (سقف ۱۴ ثانیه)، سپس پیام «در حال پردازش» — ADR-007 D14.

---

## ۱۱. جستجو و RAG

| موضوع | تصمیم | توضیح |
|---|---|---|
| نام collection | `{VECTOR_STORE_COLLECTION_NAME_PREFIX}{section}` | پیشوند از `.env` (`company_mcp_`)؛ بخش از `Section` |
| اثر انگشت مدل | `model_fingerprint = f"{model_name}:{dimension}:v1"` در metadata collection + جدول `collection_registry` | عدم تطابق ⇒ `EMBEDDING_MODEL_MISMATCH` در startup (`AC-US-ING-07`) |
| slice جستجو | dense top-`SEARCH_CANDIDATE_COUNT`، lexical top-N همان مقدار، ترکیب RRF با `SEARCH_RRF_CONSTANT` | پارامترها از `.env` |
| snippet | پنجره‌ی متن حول بهترین تطابق، برش در مرز کلمه با «…» | سقف از `.env` |
| حذف سند | `VectorStore.delete_document` با فیلتر `document_id` در metadata | idempotent (`AC-US-DOC-05.2`) |
| chunking | `Chunker` به‌ازای فرمت؛ probe های PDF صفحه‌محور، DOCX پاراگراف/سرفصل، MD سرفصل، TXT پنجره‌ی کاراکتری | اندازه/هم‌پوشانی: بخش ۱۶ |
| OCR | فقط اگر متن استخراج‌شده کمتر از آستانه باشد؛ `ocr_applied` ثبت | «یک‌بار» (`BRL-08`) |
| استخراج متن | کش در `data/extracted/<hash>.txt` | reindex بدون بازخوانی فایل/OCR |
| reconcile | مقایسه‌ی `documents(status=indexed)` با metadata collection؛ گزارش + اصلاح | فرمان CLI، خروجی JSON |

**راهبرد hybrid (قطعی — ADR-002):** dense از Chroma، lexical از `chunk_lexical` با FTS5 روی متن نرمال‌شده‌ی فارسی (`fa-v1`)، ترکیب با RRF (`SEARCH_RRF_CONSTANT=60`) در کد. hybrid بومی Chroma استفاده نمی‌شود. حذف سند، ردیف‌های FTS را در همان تراکنش پاک می‌کند؛ فرمان `reindex --lexical` بدون بازخوانی فایل ایندکس را بازمی‌سازد. snippet از متن اصلی در Chroma می‌آید.

**چرا RRF و نه جمع وزنی نمره‌ها:** نمره‌ی cosine و BM25 مقیاس مشترک ندارند؛ RRF فقط رتبه را ترکیب می‌کند و نیاز به وزن‌دهی دستی ندارد (`ADR-002`).

---

## ۱۲. قوانین کدنویسی

### ۱۲٫۱ الگوریتم ادغام (پاسخ صریح به BR-17/18/19)

```text
ورودی: قوانین company (همه) + teamهای کاربر + user + agent (اگر اعلام شده)
rank: company=4 > team=3 > user=2 > agent=1
for key in همه‌ی کلیدها:
    winner[key] = قانونی با بالاترین rank
    اگر قانونی با rank پایین‌تر برای همان key وجود دارد → حذف (override)
خروجی: مرتب‌شده بر اساس rank نزولی، سپس rule_key صعودی
```

- **«سطح پایین‌تر تا وقتی معتبر است که قوانین بالاتر را رعایت کند»** یعنی: برای هر `key` فقط یک برنده وجود دارد و آن همیشه بالاترین سطح است؛ قانون پایین‌تر با `key` جدید (که بالاتر ندارد) اضافه می‌شود.
- **سطوح بالاتر لازم نیست قوانین پایین‌تر را بدانند:** merge فقط در زمان خواندن انجام می‌شود؛ هیچ سطحی در زمان نوشتن از سطح دیگر مطلع نمی‌شود.
- **نمونه:** company: `variable-naming = camelCase` · team: `variable-naming = snake_case` ⇒ خروجی `camelCase` (شرکت برنده). team: `log-format = JSON` (کلید جدید) ⇒ در خروجی می‌آید.

### ۱۲٫۲ هشدار هم‌پوشانی (بدون LLM)

- هنگام ذخیره: embed(title + body) و مقایسه با قوانین **همه‌ی سطوح**؛ هر قانون با `cosine ≥ آستانه` در پاسخ `warnings` برمی‌گردد (سقف ۵ مورد).
- **آستانه: `CODING_RULE_CONFLICT_SIMILARITY=0.86`** (ADR-007 D3). قانون با `rule_key` یکسان، **override عمدی** است و هشدار نمی‌گیرد؛ فقط کلیدهای متفاوت با متن مشابه هشدار می‌دهند. کالیبراسیون روی ۲۰ جفت در spike ۶ انجام و نتیجه در ADR-007 ثبت می‌شود.
- هشدار **مانع ذخیره نیست**؛ ادمین تصمیم می‌گیرد (`AC-US-RULE-04.1`).
- اگر embedding در دسترس نبود: ذخیره انجام می‌شود و `warnings_unavailable=true` برمی‌گردد (`AC-US-RULE-04.4`).

### ۱۲٫۳ برش خروجی

- اگر حجم > `CODING_RULES_MAX_CHARACTERS`: قوانین به ترتیب rank نزولی اضافه می‌شوند تا سقف؛ در انتها `truncated=true` و شمار قوانین حذف‌شده.
- متن یک قانون بزرگ‌تر از سقف: برش با نشانه، بدون شکستن در میانه‌ی کلمه.

---

## ۱۳. MCP Gateway

| موضوع | تصمیم |
|---|---|
| رجیستری ابزار | جدول ثابت در کد: `name`, `description` یک‌خطی, `section`, `handler` |
| فهرست ابزار | `filter(sections)`؛ ترتیب ثابت برای snapshot (`AC-US-MCP-03.1`) |
| احراز | `Authorization: Bearer <token>`؛ هش و جستجو؛ بررسی `revoked_at`/`expires_at` |
| rate limit | شمارنده‌ی پنجره‌ی لغزان در حافظه، کلید = `token_id` |
| لاگ دسترسی | صف حافظه با سقف `MCP_ACCESS_LOG_QUEUE_SIZE=1000` (ADR-007 D11) و drop-with-counter؛ بدون بلاک‌کردن |
| tool اضافه | ممنوع در v1؛ افزودن نیازمند ADR و به‌روزرسانی مجموعه‌ی طلایی (`FR-MCP-07`) |

**چرا فهرست ابزار پویا در سطح gateway و نه در SDK:** حتی اگر SDK رسمی فیلتر پویا بدهد، تصمیم «چه ابزاری مجاز است» باید یک‌جا و قابل‌تست باشد؛ gateway لایه‌ی تضمین است (`ADR-004`).

---

## ۱۴. پاسخ به A1–A6

### A1 — دامنه‌ی یکتایی `content_hash` → **یکتا در هر بخش**

**تصمیم:** `UNIQUE(section, content_hash)`.

**مثال:** فایل «سیاست مرخصی.pdf» در منابع انسانی ثبت شده؛ همان فایل در مهندسی آپلود می‌شود ⇒ **سند مستقل** در مهندسی ساخته می‌شود (نه ارجاع به سند HR).

**دلیل:**
1. هر بخش collection و scope جدا دارد؛ ارجاع به سند بخش دیگر یعنی مهندسی به «سند HR» اشاره کند — و لو فقط شناسه، معنای مرز را می‌شکند و در UI گیج‌کننده است.
2. حذف سند در یک بخش نباید سند بخش دیگر را از ایندکس بیندازد؛ با یکتایی جهانی این وابستگی پنهان ساخته می‌شود.
3. آمار «تعداد سند هر بخش» (Dashboard) با یکتایی جهانی دیگر معنای روشنی ندارد.

**هزینه:** همان فایل دوبار ذخیره/ایندکس می‌شود. با حجم سازمانی معقول پذیرفتنی است؛ اگر بعداً مهم شد، ارجاع با `document_aliases` در همان بخش قابل افزودن است (ADR جدا).

### A2 — retention با مقدار صفر/منفی → **رد پیکربندی، بدون حذف**

**تصمیم:** `AUDIT_LOG_RETENTION_DAYS` باید عدد صحیح ≥ ۱ باشد؛ مقدار نامعتبر در startup با fail-fast رد می‌شود و job حذف اجرا نمی‌شود.

**مثال:** اپراتور به اشتباه `AUDIT_LOG_RETENTION_DAYS=0` می‌گذارد ⇒ سرویس بالا نمی‌آید با پیام «مقدار باید ≥ ۱ باشد»؛ لاگ‌ها دست‌نخورده می‌مانند.

**دلیل:** در حالت ۰، تفسیر طبیعی «حذف همه» است که پاک‌کردن کل ردّ حسابرسی به‌خاطر یک تایپو است. `BR-40` می‌گوید حذف فقط با job retention مجاز است — و پیکربندی نامعتبر نباید به حذف گسترده ترجمه شود.

**جایگزین ردشده:** «۰ = غیرفعال‌کردن حذف». رد شد چون دو معنا برای یک مقدار، و «غیرفعال» باید صریح باشد؛ اگر مالک بخواهد، `AUDIT_LOG_RETENTION_ENABLED=false` متغیر جدا می‌شود (نیازمند تأیید).

### A3 — اثر انگشت idempotency → **کانونیکال، ترتیب‌ناوابسته**

**تصمیم:** SHA-256 از JSON کانونیکال (کلیدهای مرتب، بدون فاصله، `ensure_ascii=false`)؛ multipart با `content_hash` فایل.

**مثال:**
```json
{"scopes": ["engineering", "company_rules"], "note": "x"}   ← درخواست اول
{"note": "x", "scopes": ["engineering", "company_rules"]}   ← درخواست دوم
```
هر دو یک اثر انگشت ⇒ بازپخش پاسخ، بدون ۴۲۲ کاذب.

**دلیل:** ۴۲۲ برای اختلاف معنایی است، نه اختلاف قالب. ترتیب کلیدهای JSON در اکثر کلاینت‌ها تضمینی نیست؛ اثر انگشت حساس به ترتیب، نرخ خطای کاذب بالایی می‌دهد و ادمین را به «کلید جدید» هل می‌دهد که همان عملیات دوباره را می‌سازد.

**مرزها:** ترتیب **آرایه‌ها** معنا دارد و مرتب نمی‌شود — به‌جز مجموعه‌هایی مثل `tags` که صریحاً مجموعه‌اند.

### A4 — سقف tagها → **۲۰ tag، هر کدام ≤ ۴۰ کاراکتر** (قطعی: ADR-007 D4)

**تصمیم:** حداکثر ۲۰ tag در هر سند (`DOCUMENT_TAG_MAX_COUNT`)؛ هر tag پس از trim حداکثر ۴۰ کاراکتر (`DOCUMENT_TAG_MAX_CHARACTERS`)؛ tag تکراری پس از `casefold` حذف می‌شود؛ tag خالی رد می‌شود.

**مثال:** ارسال ۲۱ tag ⇒ `400 VALIDATION_ERROR` با `errors[0].field="tags"`.

**دلیل:** tag در UI فقط برای سازمان‌دهی و فیلتر است و در پاسخ MCP نمی‌آید؛ سقف پایین از تبدیل‌شدن سند به انبار برچسب و از پاسخ‌های بزرگ جلوگیری می‌کند. عدد در `ADR-007` قطعی شده است.

### A5 — نرمال‌سازی نام agent → **trim + casefold، خالی = بدون هدر** (قطعی: ADR-007 D5)

**تصمیم:** `agent.name` هنگام ثبت trim می‌شود و `name_key = casefold(trim(name))` یکتا ذخیره می‌شود؛ `X-Agent-Name` با همین تابع نرمال و با `name_key` مقایسه می‌شود؛ مقدار خالی/فقط فاصله = «بدون هدر»؛ ناشناخته = بدون قوانین سطح agent + ثبت در لاگ.

**مثال:** هدر `" Claude-Code "` و agent ثبت‌شده `"Claude-Code"` ⇒ مطابق. هدر `"claude-code"` ⇒ **نیز مطابق** (casefold). ثبت agent دوم با نام `"CLAUDE-CODE"` ⇒ `400 VALIDATION_ERROR` چون `name_key` تکراری است.

**دلیل:** نام agent از هدر HTTP می‌آید و اعتبارسنجی نمی‌شود؛ مقایسه‌ی حساس به حروف باعث می‌شد کلاینتی که `claude-code` می‌فرستد **بی‌صدا** قوانین سطح agent را از دست بدهد — شکست خاموش در ابزار حاکمیت. یکتایی `name_key` هم ابهام «دو agent با حروف متفاوت» را در زمان ثبت رد می‌کند. (این تصمیم در ADR-007 نسبت به پیش‌نویس قبلی اصلاح شد.)

### A6 — ترتیب پیش‌فرض فهرست‌ها → **`created_at DESC, id DESC`** (قطعی: ADR-007)

**تصمیم:** فهرست اسناد، کاربران، تیم‌ها، agentها، tokenها و قوانین: جدیدترین اول با tie-breaker `id` (UUIDv7 مرتب بر زمان). Audit Log و MCP Access Log نیز جدیدترین اول.

**مثال:** دو سند با `created_at` یکسان (میلی‌ثانیه‌ی مشترک) ⇒ ترتیب با `id` قطعی می‌شود و صفحه‌بندی بین صفحات سطر تکراری/جاافتاده ندارد.

**دلیل:** تازه‌ترین داده محتمل‌ترین هدف ادمین است؛ tie-breaker لازم است چون صفحه‌بندی offset بدون ترتیب کل، سطر تکراری می‌دهد (`AC-US-DOC-06.1`). ترتیب صعودی برای Departments (چون ثابت است) و صفحه‌ی Coding Rules (به‌ترتیب سطح و `rule_key`) استثناست.

---

## ۱۵. اعداد و آستانه‌های قطعی‌شده

> این اعداد از `ADR-007` می‌آیند و دیگر «پیشنهاد» نیستند. مبنا و اصلاح‌های نسبت به پیش‌نویس در همان ADR آمده است. پارامترهای فنی وابسته (مدل، hybrid، parser، branch label) نیز در ADR-002/003/006/008 قطعی شده‌اند.

| ID | پارامتر | مقدار قطعی | یادداشت |
|---|---|---|---|
| D1 | chunk | ۸۰۰ کاراکتر، هم‌پوشانی ۱۲۰، سقف ۱۲۰۰ | chunk از مرز سرفصل/صفحه عبور نمی‌کند |
| D2 | OCR | صفحه با متن < ۵۰ کاراکتر ⇒ OCR همان صفحه؛ تصویر ⇒ همیشه | تصمیم سطح صفحه (اصلاح ADR) |
| D3 | هشدار هم‌پوشانی | cosine ≥ ۰٫۸۶، فقط `rule_key` متفاوت، حداکثر ۵ هشدار | کالیبراسیون در spike ۶ |
| D4 | tag | ۲۰ عدد × ۴۰ کاراکتر، حذف تکراری با `casefold` | — |
| D5 | نام agent | `trim` + `casefold`، `name_key` یکتا | اصلاح ADR |
| D6 | timeout `in_progress` | ۱۲۰ ثانیه + `complete` داخل تراکنش عملیات | اصلاح ADR |
| D7 | سقف پاسخ idempotent | ۶۵۵۳۶ بایت | — |
| D8 | `Retry-After` ۴۰۹ | ۲ ثانیه | — |
| D9 | `busy_timeout` | ۵۰۰۰ms | — |
| D10 | صفحه‌بندی | پیش‌فرض ۲۰، حداکثر ۱۰۰ | — |
| D11 | صف لاگ دسترسی | ۱۰۰۰ | — |
| D12 | کارایی | جستجو p95 ≤ ۳s؛ ingestion بدون OCR ≤ ۱۲۰s/۲۵MB؛ با OCR ≤ ۳۶۰s/۲۵MB؛ RAM ≤ ۲GB (بدون Chroma) | اصلاح ADR |
| D13 | پاک‌سازی idempotency | هر ۳۶۰۰ ثانیه | — |
| D14 | تلاش فرانت روی ۴۰۹ | ۳ تلاش، backoff ۲/۴/۸ (سقف ۱۴s) | اصلاح ADR |
| D15 | sweep رکورد کهنه | هر ۳۰ ثانیه | افزوده در ADR |

---

## ۱۶. تست و کیفیت

| نوع | ابزار | دامنه | ACهای نماینده |
|---|---|---|---|
| واحد دامنه | pytest | merge قوانین، canonical JSON، برش سقف | AC-US-RULE-02/03/06، AC-US-IDEM-03 |
| معماری | import-linter | مرز ماژول‌ها | AC-US-OPS-09.1 |
| دسترسی | pytest + fixture دو token | نشت بین بخش‌ها | AC-US-ACC-04، AC-US-MCP-02، AC-US-SRCH-02 |
| idempotency | pytest + هم‌زمانی asyncio | claim/replay/409/422 | AC-US-IDEM-01..06 |
| قرارداد | schemathesis + snapshot | API و ابزارهای MCP | AC-US-API-06، AC-US-MCP-03 |
| نگاشت خطا | pytest | هر کد پایدار → status و بدنه | AC-US-API-03 |
| eval بازیابی | اسکریپت بدون LLM | Recall@k، MRR | AC-US-SRCH-06 |
| eval انتخاب ابزار | اسکریپت + مجموعه‌ی طلایی | دقت ابزار | AC-US-MCP-07 |
| UI | بازبینی DESIGN §۱۵ + تست composable | تم، RTL، pending | AC-US-UI-04..08، AC-US-IDEM-06 |

**قواعد:** تست فقط برای رفتار واقعی (`BRL-11`)؛ هر تست به شناسه‌ی AC در docstring اشاره می‌کند تا ردیابی حفظ شود؛ تست‌های زمان‌محور از `Clock` تزریقی استفاده می‌کنند.

---

## ۱۷. مشاهده‌پذیری و health

- لاگ JSON با `request_id`، `route`، `status`، `duration_ms`، `module`؛ بدون secret (`AC-US-OPS-04`).
- `/health/live`: زنده‌بودن process. `/health/ready`: اتصال DB مرکزی، DB لاگ دسترسی، Chroma و تطابق اثر انگشت مدل.
- شمارنده‌های عملیاتی (لاگ ساخت‌یافته، نه متریک سنگین): ازدست‌رفته‌ی صف لاگ، jobهای `failed`، رکوردهای in_progress، مدت آخرین ingestion.
- هیچ آنالیتیکس یا تله‌متری بیرونی (NFR-08).

---

## ۱۸. استقرار

```text
proxy (nginx، تنها پورت منتشرشده)
 ├─ /          → app (Nuxt SSR/استاتیک سروشده توسط app worker یا پراکسی)
 └─ /api, /mcp → app (FastAPI)
app ──► chroma (شبکه‌ی داخلی)
worker ──► chroma, core.db, mcp_access.db
volumes: data/ (core.db، files/، extracted/)، chroma-data/
```

- `app` و `worker` هر دو non-root؛ volumeها با مالکیت کاربر کانتینر.
- در هر فاز، Compose فقط سرویس‌های همان فاز (مثلاً B1: `app` + `proxy`، بدون `chroma`).
- backup: `sqlite3 .backup` برای دو DB + snapshot از `data/files`/`chroma-data` در یک اسکریپت با خروجی JSON.

---

## ۱۹. ADRهای لازم پیش از پیاده‌سازی

| ADR | موضوع | وضعیت |
|---|---|---|
| ADR-001 | پذیرش ریسک دسترسی کامل ادمین + audit | **تأییدشده** — `docs/adr/ADR-001-admin-full-access-risk.md` |
| ADR-002 | hybrid: FTS5 + RRF | **تأییدشده** — `docs/adr/ADR-002-hybrid-search-fts5-rrf.md` |
| ADR-003 | parser و OCR | **تأییدشده** — `docs/adr/ADR-003-parser-and-ocr.md` |
| ADR-004 | رجیستری ابزار و فهرست پویا | **تأییدشده** — `docs/adr/ADR-004-mcp-tool-registry.md` |
| ADR-005 | اثر انگشت مدل و re-index | **تأییدشده** — `docs/adr/ADR-005-embedding-fingerprint-and-reindex.md` |
| ADR-006 | Alembic branch به‌ازای ماژول | **تأییدشده** — `docs/adr/ADR-006-alembic-branch-per-module.md` |
| ADR-007 | تصمیم‌های A1–A6 و اعداد D1–D15 | **تأییدشده** — `docs/adr/ADR-007-td-numeric-decisions.md` |
| ADR-008 | مدل embedding و بودجه‌ی CPU | **تأییدشده** — `docs/adr/ADR-008-embedding-model-and-cpu-budget.md` |

---

## ۲۰. گام بعد

پس از تأیید این TD و ADR-007: نگارش `docs/adr/ADR-00x-*.md`، سپس `docs/plan.md` با فازهای B1…B7 و گام‌های `P<n>-S<nn>`، و سپس پیاده‌سازی فازبه‌فاز. تا تأیید، هیچ کدی نوشته نمی‌شود.
