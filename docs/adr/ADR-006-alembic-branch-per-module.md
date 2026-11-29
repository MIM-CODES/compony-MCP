# ADR-006 — Alembic با یک branch به‌ازای هر ماژول

| مورد | مقدار |
|---|---|
| وضعیت | **تأییدشده** (۱۴۰۵/۰۹/۰۷) — جانشین «پیشنهاد TD / باز — spike ۴» |
| مرتبط | `BR-45` (استقلال ماژول‌ها)، `NFR-05`، TD §۸ |
| اثر بر | `alembic.ini`، `migrations/`، CI |

## زمینه

`BR-45` می‌گوید تغییر در یک بخش پروژه نباید در بخش دیگر تغییر ایجاد کند و migration هر ماژول مستقل باشد. SQLite هم `ALTER TABLE` محدود دارد و بدون `batch mode` بسیاری از تغییرها ممکن نیست. TD دو گزینه داشت: branch label به‌ازای ماژول، یا یک history خطی با پیشوند نام.

## تصمیم

1. **یک DB، یک Alembic env، شش branch label**: `identity`، `access`، `knowledge`، `coding_rules`، `audit`، `idempotency`.
2. ساختار پوشه‌ها:

```text
migrations/
  env.py
  script.py.mako
  versions/
    identity/...
    access/...
    knowledge/...
    coding_rules/...
    audit/...
    idempotency/...
```

`alembic.ini`: `version_locations = migrations/versions/identity migrations/versions/access ...`، `file_template = %%(rev)s_%%(slug)s`، و نام‌گذاری فایل با پیشوند ماژول در `slug` (مثلاً `knowledge_add_chunk_lexical`).
3. **`depends_on` بین branchها استفاده نمی‌شود**؛ هر branch مستقل است و ترتیب اجرا در `env.py` ثابت است: `identity → access → knowledge → coding_rules → audit → idempotency`. دلیل: وابستگی متقابل، استقلال ماژول را می‌شکند؛ اگر ماژولی به جدول ماژول دیگر نیاز داشت، یعنی مرز طراحی اشتباه است (TD §۳).
4. **`naming_convention` سراسری** روی `MetaData` (لازم برای batch mode و downgrade قابل‌پیش‌بینی):

```python
NAMING = {"ix": "ix_%(table_name)s_%(column_0_name)s",
          "uq": "uq_%(table_name)s_%(column_0_name)s",
          "ck": "ck_%(table_name)s_%(constraint_name)s",
          "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
          "pk": "pk_%(table_name)s"}
```

5. **`render_as_batch=True`** برای SQLite؛ هر تغییر ستون به‌صورت table-rebuild امن انجام می‌شود.
6. **ممنوعیت صریح در review و تست:** هیچ migration‌ای در branch یک ماژول، جدول ماژول دیگر را تغییر نمی‌دهد و هیچ FK بین‌ماژولی نمی‌سازد.
7. **CI** سه کار می‌کند: `alembic upgrade head` از DB خالی؛ `downgrade -1` و `upgrade` برای هر branch؛ تست اسکن `PRAGMA foreign_key_list` روی همه‌ی جدول‌ها برای رد FK بین‌ماژولی (نقشه‌ی جدول→ماژول از یک فایل ثابت خوانده می‌شود).

## جایگزین‌های ردشده

| جایگزین | چرا رد شد |
|---|---|
| یک history خطی | هر migration به ترتیب global وابسته می‌شود؛ دو تیم روی دو ماژول، head مشترک می‌سازند و `BR-45` نقض می‌شود |
| DB جدا به‌ازای هر ماژول | تراکنش چندماژولی (سند + audit) غیرممکن می‌شود؛ `BR-37` شکسته می‌شود |
| SQL خام بدون Alembic | بدون downgrade و بدون ردیابی؛ drift بین مدل و DB |
| autogenerate بدون branch | Alembic همه‌ی جدول‌ها را در یک revision می‌بیند و مرز را نادیده می‌گیرد |

## پیامدها

**مثبت:** هر ماژول تاریخچه‌ی مستقل و قابل‌برگشت دارد؛ merge conflict در migration تقریباً حذف می‌شود؛ batch mode اجازه‌ی تغییر اسکیمای SQLite می‌دهد.

**منفی:** راه‌اندازی اولیه‌ی env کمی پیچیده‌تر است؛ `alembic heads` چند head نشان می‌دهد و باید با `upgrade head` (نه `heads`) در محیط‌های چندbranchی با احتیاط رفتار شود — ترتیب در `env.py` ثابت شده تا این ابهام حذف شود.

## تأیید و بازنگری

spike ۴ نقش تأییدکننده دارد: باید نشان دهد Alembic با `version_locations` چندپوشه‌ای و batch mode روی SQLite بدون خطا کار می‌کند. اگر محدودیتی پیدا شد (مثلاً رفتار `depends_on`)، اصلاحیه‌ی همین ADR لازم است، نه تغییر خاموش ساختار پوشه‌ها.
