# ADRها — فهرست و وضعیت

| ADR | موضوع | وضعیت | تصمیم در یک خط |
|---|---|---|---|
| [ADR-001](ADR-001-admin-full-access-risk.md) | پذیرش ریسک دسترسی کامل ادمین | تأییدشده | یک نقش ادمین با دسترسی کامل؛ کاهش ریسک با audit تراکنشی، نه پیشگیری |
| [ADR-002](ADR-002-hybrid-search-fts5-rrf.md) | جستجوی hybrid | تأییدشده | dense با Chroma + lexical با FTS5 و RRF k=60 در کد؛ بدون hybrid بومی Chroma |
| [ADR-003](ADR-003-parser-and-ocr.md) | استخراج متن و OCR | تأییدشده | PyMuPDF + python-docx + Tesseract (fas+eng)، OCR در سطح صفحه |
| [ADR-004](ADR-004-mcp-tool-registry.md) | رجیستری ابزار MCP | تأییدشده | پنج ابزار ثابت، فهرست پویا در gateway از scope، Streamable HTTP، توضیح انگلیسی |
| [ADR-005](ADR-005-embedding-fingerprint-and-reindex.md) | اثر انگشت مدل و re-index | تأییدشده | fingerprint از مدل/ابعاد/نرمال‌سازی/پروپمت؛ عدم تطابق ⇒ fail-fast + reindex دستی |
| [ADR-006](ADR-006-alembic-branch-per-module.md) | migration هر ماژول | تأییدشده | یک DB، شش branch label، batch mode، بدون FK بین‌ماژولی |
| [ADR-007](ADR-007-td-numeric-decisions.md) | اعداد و آستانه‌های TD | تأییدشده | D1–D15 قطعی؛ چهار اصلاح فنی نسبت به پیش‌نویس |
| [ADR-008](ADR-008-embedding-model-and-cpu-budget.md) | مدل embedding و بودجه‌ی CPU | تأییدشده | `multilingual-e5-small` (۳۸۴)، بودجه‌ی ۲GB، گیت نسبی eval |

## قواعد این پوشه

- هر تصمیم جدید یا تغییر تصمیم قبلی = ADR جدید یا **اصلاحیه‌ی صریح** همان ADR؛ ویرایش خاموش ممنوع.
- هر ADR باید بخش «جایگزین‌های ردشده» و «پیامدها» داشته باشد؛ ADR بدون جایگزین، تصمیم نیست.
- ارجاع‌ها به شناسه‌های BRD/PRD/AC و بخش‌های TD داده می‌شود، نه به شماره‌ی خط.
- ADRهای وابسته به spike (۰۰۲، ۰۰۳، ۰۰۴، ۰۰۵، ۰۰۶، ۰۰۸) تصمیم را **قبل** از spike گرفته‌اند؛ spike فقط نقش تأییدکننده دارد و اگر داده خلاف تصمیم را نشان داد، اصلاحیه الزامی است.
