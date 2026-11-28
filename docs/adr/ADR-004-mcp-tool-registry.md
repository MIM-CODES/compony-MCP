# ADR-004 — رجیستری ابزار MCP: پنج ابزار ثابت، فهرست پویا در gateway

| مورد | مقدار |
|---|---|
| وضعیت | **تأییدشده** (۱۴۰۵/۰۹/۰۷) — جانشین «باز — spike ۵» |
| مرتبط | `BR-01`، `BR-02`، `BR-03` (مجموعه‌ی طلایی)، `BR-04` (خروجی کمینه)، `BR-27` (عدم نشت)، `FR-MCP-01..07` |
| اثر بر | TD §۱۳، `mcp_gateway`، `AC-US-MCP-02/03/07` |

## زمینه

`BR-01` می‌گوید دسترسی و فهرست ابزار فقط از token تعیین شود و هیچ پارامتر درخواست نتواند scope را گسترش دهد. `BR-02` برای هر بخش مجاز یک ابزار با نام مشخص و توضیح یک‌خطی الزام می‌کند. `BR-27` می‌گوید کاربر بدون scope نباید حتی وجود محتوای آن بخش را بفهمد. TD این را به spike ۵ (قابلیت SDK) واگذار کرده بود.

**نکته‌ی کلیدی:** هیچ‌گاه به «فیلتر خودکار SDK» تکیه نمی‌کنیم. حتی اگر SDK چنین قابلیتی بدهد، تصمیم «چه ابزاری مجاز است» باید در کد ما و قابل‌تست باشد؛ SDK فقط لایه‌ی پروتکل است.

## تصمیم

### ۴٫۱ رجیستری ثابت در کد

```python
@dataclass(frozen=True)
class ToolSpec:
    name: str            # نام ثابت، انگلیسی، snake_case
    section: Section     # بخشی که scope آن لازم است
    description: str     # یک خط انگلیسی، «کی استفاده شود»
    input_schema: dict   # JSON Schema: query (required, 1..500), limit (optional, 1..5)
    handler: Callable[[ToolContext, dict], Awaitable[ToolResult]]
```

| نام | بخش | توضیح یک‌خطی |
|---|---|---|
| `search_accounting` | `accounting` | Search accounting documents (invoices, payroll, tax, financial procedures). Use for finance and accounting questions. |
| `search_human_resources` | `human_resources` | Search HR documents (policies, leave, contracts, onboarding). Use for people and employment questions. |
| `search_engineering` | `engineering` | Search engineering documents (architecture, runbooks, technical standards). Use for system and technical questions. |
| `search_company_rules` | `company_rules` | Search company-wide rules and policy documents. Use for general policy questions not tied to one department. |
| `get_coding_rules` | `company_rules` | Get the merged coding rules for a developer (company, team, user, agent). Use before writing or reviewing code. |

**زبان توضیح: انگلیسی.** دلیل: نام ابزارها انگلیسی است و مدل‌ها برای انتخاب ابزار روی توضیح انگلیسی آموزش دیده‌اند؛ مخلوط فارسی/انگلیسی در فهرست، دقت انتخاب را کم می‌کند. برچسب فارسی ابزارها در UI از `DESIGN.md` می‌آید، نه از این فیلد.

### ۴٫۲ فهرست پویا

```text
sections = ScopeResolver.sections_for(token)     # تنها منبع
tools    = [t for t in REGISTRY if t.section in sections]     # ترتیب ثابت رجیستری
```

- `list_tools` فقط همین فهرست را برمی‌گرداند (`AC-US-MCP-02.1`).
- فراخوانی ابزار بیرون scope: **`403 FORBIDDEN` با پیام عمومی** — نه `NOT_FOUND` با نام ابزار، نه پیام «ابزار وجود ندارد» که وجودش را تأیید کند.
- نام ابزار ناشناخته (اشتباه تایپی): همان `403 FORBIDDEN` عمومی؛ تفکیک این دو حالت فقط در لاگ داخلی.
- `get_coding_rules` به scope `company_rules` نیاز دارد و پارامتر `X-Agent-Name` از هدر خوانده می‌شود، نه از ورودی ابزار (جلوگیری از جعل سطح agent توسط مدل).

### ۴٫۳ پروتکل و انتقال

- SDK رسمی Python (`mcp`) با **low-level server** و هندلرهای `list_tools` / `call_tool`.
- انتقال: **Streamable HTTP** روی `/mcp`، بی‌حالت، احراز با `Authorization: Bearer` در هر درخواست.
- هیچ tool دادن/گرفتن اضافه‌ای در v1؛ تغییر مجموعه فقط با ADR و به‌روزرسانی مجموعه‌ی طلایی (`FR-MCP-07`).
- خروجی ابزار: `content` متنی کوتاه (snippetها) + `structuredContent` با فهرست `{title, snippet, section, document_id, rank}`؛ سقف تعداد و طول از `.env` (`MCP_SEARCH_RESULT_COUNT`، `MCP_SEARCH_SNIPPET_MAX_CHARACTERS`).

## جایگزین‌های ردشده

| جایگزین | چرا رد شد |
|---|---|
| stdio transport | هر کلاینت یک process جدا می‌خواهد؛ audit مرکزی، rate limit و scope واحد از دست می‌رود |
| یک ابزار عمومی `search(query, section)` | پارامتر `section` توسط مدل/کاربر قابل دست‌کاری است و `BR-01`/`BR-27` را نقض می‌کند |
| تعریف ابزارها در DB (پویا توسط ادمین) | سطح حمله و پیچیدگی؛ `FR-MCP-07` تغییر مجموعه را به ADR محدود کرده |
| تکیه بر فیلتر SDK | تصمیم دسترسی باید در کد ما و قابل‌تست باشد؛ رفتار SDK بین نسخه‌ها تضمینی نیست |
| توضیح فارسی ابزار | افت دقت انتخاب ابزار در مدل‌ها؛ برچسب فارسی در UI کافی است |
| SSE قدیمی | منسوخ؛ Streamable HTTP مسیر رسمی است |

## پیامدها

**مثبت:** مدل دسترسی یک‌جا و قابل‌اثبات؛ عدم نشت وجود بخش‌های غیرمجاز؛ تست snapshot ساده برای پنج ترکیب scope.

**منفی:** افزودن ابزار جدید کد + ADR + به‌روزرسانی مجموعه‌ی طلایی می‌خواهد (عامدانه)؛ توضیح انگلیسی یعنی ادمین فارسی‌زبان برای ویرایش آن به تیم فنی وابسته است.

## تأیید و بازنگری

spike ۵ فقط تأیید می‌کند که SDK انتخابی `list_tools` پویا و Streamable HTTP بی‌حالت را در نسخه‌ی قفل‌شده پشتیبانی می‌کند. **گیت کیفیت انتخاب ابزار** (مجموعه‌ی ۳۰ سؤالی، `BR-03`): هر تغییر نام/توضیح باید بدون افت نسبت به baseline ثبت‌شده عبور کند؛ عدد baseline در اولین اجرا در همین ADR ثبت می‌شود (گیت نسبی، بدون آستانه‌ی اختراعی).
