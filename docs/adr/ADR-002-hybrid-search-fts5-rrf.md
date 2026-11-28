# ADR-002 — جستجوی hybrid: FTS5 محلی + RRF به‌جای hybrid بومی Chroma

| مورد | مقدار |
|---|---|
| وضعیت | **تأییدشده** (۱۴۰۵/۰۹/۰۷) — جانشین «وابسته به spike ۱» در TD |
| مرتبط | `BR-13` (hybrid + جداسازی از یک نقطه)، `BR-15` (eval)، `NFR-03` (وابستگی کم)، TD §۱۱ |
| پیش‌نیاز | ADR-005 (اثر انگشت مدل)، ADR-008 (مدل embedding) |

## زمینه

`BR-13` جستجوی hybrid (dense + lexical با RRF) را الزام می‌کند. Chroma در برخی نسخه‌ها قابلیت hybrid/BM25 دارد، اما رفتار آن به نسخه، تنظیمات collection و tokenizer وابسته است و برای فارسی کنترل ما روی نرمال‌سازی و شکستن کلمات را نمی‌دهد. TD این را به spike ۱ واگذار کرده بود.

## تصمیم

1. **dense فقط با Chroma**؛ هیچ اتکایی به hybrid بومی Chroma نداریم و از آن استفاده نمی‌کنیم.
2. **lexical با SQLite FTS5** در ماژول `knowledge`، در همان DB مرکزی:

```sql
chunk_lexical(chunk_id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id),
              section TEXT NOT NULL, body_normalized TEXT NOT NULL)
CREATE VIRTUAL TABLE chunk_lexical_fts USING fts5(
  body_normalized, content='chunk_lexical', content_rowid='rowid',
  tokenize="unicode61 remove_diacritics 2")
```

3. **نرمال‌سازی فارسی پیش از ایندکس و پیش از پرس‌وجو** (یک تابع مشترک، `text_normalization_version = "fa-v1"`): `ي→ی`، `ك→ک`، `ۀ→ه`، حذف ZWNJ (U+200C) با جایگزینی به فاصله، یکسان‌سازی اعداد فارسی/عربی به ASCII، جمع‌کردن فاصله‌های تکراری. متن اصلی chunk دست‌نخورده در Chroma می‌ماند و snippet از همان می‌آید.
4. **ادغام با RRF**: دو فهرست رتبه‌بندی‌شده (dense از Chroma، lexical با `bm25()`)، طول هر کدام `SEARCH_CANDIDATE_COUNT`، سپس

```text
score(chunk) = Σ_list 1 / (SEARCH_RRF_CONSTANT + rank_list(chunk))     # k=60 از .env
```

مرتب‌سازی نهایی: score نزولی، سپس dense_score نزولی، سپس `chunk_id` (قطعی برای صفحه‌بندی و تست).
5. **حذف هم‌تراز با سند**: حذف سند در همان تراکنش، ردیف‌های `chunk_lexical` و ایندکس FTS را پاک می‌کند (`INSERT INTO chunk_lexical_fts(chunk_lexical_fts, rowid, body_normalized) VALUES('delete', ...)` پیش از DELETE).
6. **snippet برای hitهای فقط-lexical**: از `VectorStore.get(ids)` گرفته می‌شود؛ اگر chunk در Chroma نبود (ناسازگاری)، hit حذف و در شمارنده‌ی reconcile ثبت می‌شود.
7. **فرمان `reindex --lexical`** برای بازسازی کامل ایندکس از `chunk_lexical` (بدون بازخوانی فایل).

## جایگزین‌های ردشده

| جایگزین | چرا رد شد |
|---|---|
| hybrid بومی Chroma | کنترل tokenizer و نرمال‌سازی فارسی ندارد؛ رفتارش با ارتقای نسخه می‌تواند خاموش تغییر کند؛ تست offline سخت است |
| `rank_bm25` در حافظه | ساخت ایندکس در هر startup، مصرف RAM موازی با Chroma، از دست رفتن ایندکس با restart |
| FTS سراسری در Postgres | سرویس جدید در برابر `NFR-03`؛ مهاجرت DB لازم می‌شود |
| Elasticsearch/OpenSearch | سنگین، خارج از بودجه‌ی RAM و وابستگی |
| فقط dense (بدون lexical) | `BR-13` را نقض می‌کند؛ نام‌های دقیق، کدها و اصطلاحات فنی ضعیف بازیابی می‌شوند |

## پیامدها

**مثبت:** یک مسیر امتیازدهی قابل‌تست و قطعی؛ نرمال‌سازی فارسی تحت کنترل؛ حذف هم‌تراکنشی؛ هزینه‌ی صفر سرویس اضافه؛ reindex واژگانی بدون OCR دوباره.

**منفی:** متن chunk دو بار ذخیره می‌شود (Chroma + FTS) — با chunk ۸۰۰ کاراکتری و اسناد سازمانی، حجم ناچیز است؛ دو ایندکس باید با هم reconcile شوند (فرمان موجود)؛ snippetِ hitهای فقط-lexical یک رفت‌وبرگشت `get` اضافه دارد.

**ریسک پذیرفته‌شده:** FTS5 درک ریخت‌شناسی فارسی ندارد (جمع، پیشوند، «می‌»). کاهش: نرمال‌سازی + پرس‌وجوی OR روی توکن‌ها + سهم dense در RRF. اگر eval نشان داد، trigram tokenizer به‌عنوان یک متغیر قابل‌سنجش در ADR بعدی بررسی می‌شود.

## تأیید و بازنگری

spike ۱ دیگر «تصمیم‌گیر» نیست؛ فقط **تأییدکننده** است: باید نشان دهد Recall@5 ترکیب FTS5+RRF از dense خالی بهتر است. اگر بهتر نبود، اصلاحیه‌ی همین ADR لازم است. مجموعه‌ی eval: طبق ADR-008 (گیت نسبی).
