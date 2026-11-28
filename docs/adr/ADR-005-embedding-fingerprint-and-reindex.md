# ADR-005 — اثر انگشت مدل embedding و رفتار re-index

| مورد | مقدار |
|---|---|
| وضعیت | **تأییدشده** (۱۴۰۵/۰۹/۰۷) — جانشین «پیشنهاد TD» |
| مرتبط | `BR-14` (خطای صریح startup + فرمان re-index)، `NFR-13`، `EMBEDDING_MODEL_MISMATCH`، ADR-002، ADR-008 |
| اثر بر | TD §۱۱، `collection_registry`، health/ready |

## زمینه

اگر مدل embedding عوض شود و بردارهای قدیمی بمانند، جستجو نتایج بی‌معنا می‌دهد بدون هیچ خطایی. `BR-14` خطای صریح در startup و فرمان re-index را الزام می‌کند. TD فقط گفته بود «اثر انگشت مدل کنار collection»؛ اینکه اثر انگشت از چه ساخته شود و در عدم تطابق **دقیقاً** چه اتفاقی بیفتد، تصمیم این ADR است.

## تصمیم

### ۵٫۱ ترکیب اثر انگشت

```text
model_fingerprint = "v1|" + model_name + "|dim=" + dimension
                  + "|norm=" + text_normalization_version
                  + "|prompt=" + embedding_prompt_version
                  + "|maxseq=" + max_sequence_length
```

مثال: `v1|intfloat/multilingual-e5-small|dim=384|norm=fa-v1|prompt=e5-v1|maxseq=512`

چهار جزء، چون هر کدام بردار را بی‌اعتبار می‌کند:

| جزء | چرا |
|---|---|
| `model_name` | تغییر مدل = فضای برداری متفاوت |
| `dimension` | محافظت در برابر مدل هم‌نام با ابعاد دیگر (quantization/نسخه) |
| `text_normalization_version` | نرمال‌سازی فارسی متن **پیش از** embedding بخشی از ورودی مدل است |
| `embedding_prompt_version` | پیشوندهای E5 (`passage:`/`query:`) بخشی از قرارداد مدل‌اند؛ تغییرشان بردار را جابه‌جا می‌کند |

- ذخیره در جدول `collection_registry(section, model_fingerprint, vector_dimension, updated_at)` **و** در `metadata` همان collection در Chroma.
- `dimension` واقعی در اولین embed اندازه‌گیری و ثبت می‌شود، نه از config حدس زده شود.

### ۵٫۲ رفتار در عدم تطابق (fail-fast)

```text
startup:
  برای هر section موجود:
      fp_registry  = collection_registry.model_fingerprint
      fp_metadata  = chroma.collection.metadata.model_fingerprint
      fp_current   = fingerprint از config
      اگر هر سه برابر نبودند:
          log.error(code=EMBEDDING_MODEL_MISMATCH, section, expected, found)
          app: ready=false، مسیرهای جستجو 503 EMBEDDING_MODEL_MISMATCH
          worker: پردازش job جدید را شروع نمی‌کند
          هیچ re-embed خودکاری انجام نمی‌شود
```

- مسیرهای غیرجستجو (پنل، CRUD) بالا می‌آیند تا ادمین بتواند re-index را اجرا کند.
- `/health/ready` با `503` و بدنه‌ی `{status:"down", reason:"EMBEDDING_MODEL_MISMATCH", sections:[...]}`.
- collection بدون metadata (ساخته‌شده با نسخه‌ی قدیمی): همان خطا، با راهنمای `--rebuild-collection`.

### ۵٫۳ فرمان re-index

```bash
python -m company_mcp.cli reindex --section engineering [--rebuild-collection] [--dry-run]
```

- منبع متن: جدول `chunk_lexical` (ADR-002) — **بدون بازخوانی فایل و بدون OCR دوباره** (`BR-09`).
- اگر `chunk_lexical` برای سندی خالی بود، متن از `data/extracted/<hash>.txt` خوانده می‌شود؛ اگر آن هم نبود، سند در گزارش `needs_reingest` می‌خورد و وضعیتش تغییر نمی‌کند.
- ترتیب: embed در batch → upsert → و فقط پس از موفقیت کامل، `collection_registry` به‌روزرسانی می‌شود. شکست در میانه ⇒ fingerprint قدیمی می‌ماند و startup همچنان خطا می‌دهد (وضعیت نیمه‌کاره پذیرفته نمی‌شود).
- `--rebuild-collection`: ساخت collection جدید با نام موقت، پرکردن، سپس swap نام؛ collection قبلی پس از موفقیت حذف می‌شود (بدون از دست رفتن سرویس).
- خروجی: JSON با `section`, `documents`, `chunks`, `embedded`, `skipped`, `failed`, `duration_ms`.

### ۵٫۴ ارتباط با دقت بازیابی

هر تغییر fingerprint یک **رخداد قابل‌حسابرسی** است: در `admin_audit_log` با `action="embedding.reindex"` و مقادیر قبلی/جدید fingerprint ثبت می‌شود (بدون متن اسناد).

## جایگزین‌های ردشده

| جایگزین | چرا رد شد |
|---|---|
| re-embed خودکار در startup | startup را دقیقه‌ها بلوکه می‌کند، در خطای میانه وضعیت نیمه‌کاره می‌سازد، و تصمیم پرهزینه را خاموش می‌گیرد |
| ادامه‌ی کار با هشدار در لاگ | `BR-14` صریحاً خطا می‌خواهد؛ نتیجه‌ی بی‌معنا بدترین حالت است |
| collection به‌ازای هر مدل (نگه‌داشتن قدیمی) | دو برابر فضای دیسک و پیچیدگی انتخاب در زمان پرس‌وجو، بدون فایده در نصب تک‌مدلی |
| ذخیره‌ی fingerprint فقط در `.env` | قابل‌مقایسه با وضعیت واقعی index نیست؛ منبع حقیقت باید کنار داده باشد |

## پیامدها

**مثبت:** تغییر مدل هرگز بی‌صدا خرابی نمی‌سازد؛ re-index سریع و بدون OCR؛ audit تغییر مدل.

**منفی:** هر تغییر نرمال‌سازی یا پیشوند E5، re-index کامل می‌خواهد (این هزینه‌ی درستی است)؛ swap collection یعنی فضای موقت دو برابر در زمان reindex.

## تأیید و بازنگری

تست‌های الزامی: `AC-US-ING-07` (عدم تطابق ⇒ خطای صریح)، reindex یک بخش بدون تأثیر بر بخش دیگر (`BR-45`)، و شکست میانه ⇒ fingerprint قبلی حفظ شود. هر تغییری در ترکیب fingerprint = اصلاحیه‌ی همین ADR.
