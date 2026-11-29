# ADR-008 — مدل embedding و بودجه‌ی CPU

| مورد | مقدار |
|---|---|
| وضعیت | **تأییدشده** (۱۴۰۵/۰۹/۰۷) — جانشین «باز — انتخاب مالک (spike ۶)» |
| مرتبط | `NFR-02` (بدون GPU)، `NFR-03`، ADR-007 D12 (RAM ≤ ۲GB)، ADR-005 (fingerprint)، ADR-002 (hybrid) |
| اثر بر | `.env`، `worker`، `app` (embedding پرس‌وجو)، `requirements` |

## زمینه

مدل embedding تعیین‌کننده‌ی کیفیت بازیابی، مصرف RAM و زمان ingestion است. `NFR-02` سرور بدون GPU را الزام می‌کند و ADR-007 سقف پایدار ۲GB برای `app+worker` (به‌جز Chroma) را قطعی کرد. انتخاب مدل قبلاً به spike ۶ و مالک واگذار شده بود.

## تصمیم

### ۸٫۱ مدل

**`intfloat/multilingual-e5-small`**

| مشخصه | مقدار |
|---|---|
| ابعاد | ۳۸۴ |
| پارامترها | ~۱۱۸M |
| حداکثر طول | ۵۱۲ توکن |
| زبان | چندزبانه (شامل فارسی و انگلیسی) |
| مجوز | MIT |
| اجرا | `sentence-transformers` روی `torch` CPU، fp32 |

**پیشوندها الزامی‌اند** (قرارداد E5): اسناد با `"passage: "` و پرس‌وجو با `"query: "`. نبود پیشوند، کیفیت را به‌طور محسوس کم می‌کند؛ بنابراین بخشی از `embedding_prompt_version = "e5-v1"` و در fingerprint (ADR-005) ثبت می‌شود.

### ۸٫۲ تنظیمات اجرا

```dotenv
EMBEDDING_MODEL_NAME=intfloat/multilingual-e5-small
EMBEDDING_MODEL_PATH=/models/multilingual-e5-small     # مسیر محلی، بدون دانلود در runtime
EMBEDDING_DEVICE=cpu
EMBEDDING_BATCH_SIZE=8
EMBEDDING_MAX_SEQUENCE_LENGTH=512
EMBEDDING_QUERY_CACHE_SIZE=256
EMBEDDING_NORMALIZE=true
TORCH_NUM_THREADS=4
```

- مدل در **هر دو process** بارگذاری می‌شود (app برای embedding پرس‌وجو، worker برای اسناد) — به همین دلیل بودجه‌ی RAM مهم است.
- بارگذاری **تنبل ولی با warmup** در startup: یک embed کوچک اجرا می‌شود تا اولین پرس‌وجو تأخیر cold-start نگیرد؛ اگر مدل/مسیر موجود نبود، `ready=false` با `EMBEDDING_MODEL_UNAVAILABLE`.
- بردارها L2-normalize می‌شوند؛ فاصله‌ی Chroma روی `cosine`.
- کش پرس‌وجو: LRU با کلید `sha256(normalized_query + prompt_version + fingerprint)`، فقط در حافظه.

### ۸٫۳ بودجه‌ی RAM (تأیید D12)

| مؤلفه | تخمین |
|---|---|
| torch CPU runtime در هر process | ~۳۵۰MB |
| وزن‌های مدل fp32 | ~۴۷۰MB |
| sentence-transformers + توکنایزر + overhead | ~۱۵۰MB |
| **هر process** | **~۹۷۰MB** |
| **app + worker** | **~۱.۹GB** |

این برآورد به سقف ۲GB نزدیک است. **قاعده‌ی اجرایی:** اندازه‌گیری واقعی RSS در اولین بیلد Docker؛ اگر مجموع از ۲GB گذشت، به ترتیب: (۱) `EMBEDDING_BATCH_SIZE=4` و `TORCH_NUM_THREADS=2`، (۲) انتقال embedding به سرویس واحد با IPC — و ثبت در اصلاحیه. سقف عوض نمی‌شود.

### ۸٫۴ مدل جایگزین

`paraphrase-multilingual-MiniLM-L12-v2` — همان ۳۸۴ بُعد، سبک‌تر، بدون پیشوند. جایگزین فقط اگر eval فارسی e5-small را رد کند؛ چون ابعاد یکی است، تعویض = تغییر `.env` + `reindex` (ADR-005)، بدون تغییر کد. **مدل سوم در v1 ممنوع.**

## جایگزین‌های ردشده

| جایگزین | چرا رد شد |
|---|---|
| `BAAI/bge-m3` | کیفیت بالا ولی ~۲GB وزن و نیاز حافظه‌ی فراتر از بودجه؛ روی CPU کند |
| `multilingual-e5-base`/`large` | ۲ تا ۴ برابر هزینه‌ی CPU و RAM برای بهبود نامعلوم در این دامنه |
| `LaBSE` | ۷۶۸ بُعد و تمرکز بر ترجمه/تشابه جمله، نه بازیابی اسناد؛ سنگین |
| embedding API (OpenAI/Cohere) | `NFR-08` (بدون سرویس بیرونی) و ارسال متن اسناد به بیرون |
| مدل تک‌زبانه‌ی فارسی | اسناد انگلیسی/مخلوط داریم (`BR-08`) |
| quantization در v1 | کاهش دقت بدون eval پایه؛ به‌عنوان بهینه‌سازی آینده با ADR |

## پیامدها

**مثبت:** کیفیت چندزبانه‌ی قابل‌قبول، ۳۸۴ بُعد (فضای ذخیره‌ی کم)، کاملاً offline، تعویض ارزان با مدل هم‌ابعاد.

**منفی:** بار حافظه‌ی نزدیک به سقف؛ cold start چند ثانیه‌ای (با warmup پوشش داده می‌شود)؛ کیفیت فارسی از مدل‌های بزرگ‌تر کمتر است — کاهش: hybrid با FTS5 (ADR-002) که بار واژگانی فارسی را جبران می‌کند.

## گیت کیفیت بازیابی

مجموعه‌ی eval (بدون LLM، `BR-15`): ۳۰ پرس‌وجوی فارسی/انگلیسی روی اسناد نمونه با پاسخ طلایی (chunk هدف).

- **گیت CI نسبی:** هیچ تغییری در chunking، نرمال‌سازی، مدل یا RRF نباید `Recall@5` یا `MRR` را بیش از **۵ درصد نسبت** به baseline ثبت‌شده کاهش دهد.
- **آستانه‌ی مطلق** پس از اولین اندازه‌گیری روی داده‌ی واقعی در همین ADR ثبت می‌شود (عدد بدون اندازه‌گیری، تصمیم نیست).
- baseline در `docs/eval/baseline.json` نگه‌داری و در هر اجرا مقایسه می‌شود؛ تغییر آن فقط با تصمیم مستند.

## تأیید و بازنگری

spike ۶ نقش تأییدکننده دارد: (۱) RSS واقعی هر process، (۲) کیفیت فارسی روی سه سند واقعی، (۳) زمان embed برای ۱۰۰ chunk. اگر هر سه در بودجه نبودند، تعویض به مدل جایگزین با اصلاحیه‌ی همین ADR و `reindex` انجام می‌شود.
