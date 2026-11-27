# DESIGN.md — پنل Admin (Company MCP)

> **وضعیت: پیش‌نویس برای تأیید مالک.** تا تأیید، هیچ کد UI نوشته نشود.
> **داده‌ی مالک (قطعی):** تم تیره و روشن، `#0D1015`، accent `#F28C28`، فارسی RTL، استایل PDF قالب، **اختصاصی و غیر generic**.
> **سایر موارد این فایل پیشنهاد طراحی‌اند** و در بخش ۱۷ فهرست شده‌اند. منبع هر مقدار کنار آن آمده (`مالک`، `PDF`، `برند مالک`، `پیشنهاد`).
> منبع «PDF»: رنگ‌ها از خود فایل `MimCode-website-Template.pdf` با نمونه‌برداری پیکسلی خوانده شد: پس‌زمینه `#F3F3F3`، آبی PDF `#5170FF` (در این پنل با `#F28C28` جایگزین می‌شود).

## ۱. هویت: «blueprint ادیتوریال»
از PDF سه چیز را به ارث می‌برد، با accent نارنجی:
1. **تیتر خیلی درشت و ضخیم** (یک رنگ accent) با فضای خالی زیاد.
2. **قاب خط‌نازک (outline) با گوشه‌ی تقریباً تیز و یک «tab» کوتاه و پررنگ** که روی لبه‌ی پایین قاب می‌نشیند.
3. **جزئیات کوچک تکرارشونده:** خط افقی نازک، آیکن دایره‌ای outline، خوشه‌ی نقطه‌ی مثلثی (۳-۲-۱).

رنگ **فقط یک accent** (نارنجی)؛ بقیه خنثی. صفحه‌های داده (جدول/فرم) چگال و آرام‌اند؛ درشتی تیتر فقط در سرصفحه‌ی صفحه.

**چیزهایی که این طراحی را «generic AI» می‌کند و ممنوع‌اند:** گرادیان بنفش/آبی، glassmorphism و blur، سایه‌ی نرم و بزرگ، کارت‌های با گوشه‌ی ≥ ۱۲px، emoji به‌جای آیکن، تصویر stock یا ایلوستریشن عمومی، hero وسط‌چین، چند accent هم‌زمان.

## ۲. Tokens (CSS variables)
`<html data-theme="dark|light">`؛ پیش‌فرض از `prefers-color-scheme`. منبع رنگ‌های تیره: `مالک` (`#0D1015`، `#F28C28`) و `برند مالک` (بقیه). تم روشن: `PDF` + محاسبه‌ی کنتراست.

```css
:root[data-theme="dark"] {
  --color-bg:            #0D1015;  /* مالک */
  --color-surface:       #141922;  /* برند مالک */
  --color-surface-raised:#1C2330;  /* برند مالک */
  --color-line:          #2A3342;  /* تزئینی/جداکننده */
  --color-line-strong:   #68758E;  /* مرز کنترل‌ها (≥3:1) */
  --color-text:          #F4EEE6;
  --color-text-muted:    #8A94A6;
  --color-accent:        #F28C28;  /* مالک */
  --color-accent-hover:  #FFA94D;
  --color-accent-ink:    #1A0F03;  /* متن روی accent */
  --color-accent-text:   #F28C28;  /* لینک/متن نارنجی */
  --color-display:       #F28C28;  /* تیتر درشت */
  --color-danger:  #FF7A7A;  --color-success:#6EE7A0;  --color-warning:#F2C14E;
}
:root[data-theme="light"] {
  --color-bg:            #F3F3F3;  /* PDF */
  --color-surface:       #FAFAFA;
  --color-surface-raised:#FFFFFF;
  --color-line:          #D4D7DD;
  --color-line-strong:   #7D8696;
  --color-text:          #1B1D22;
  --color-text-muted:    #5A6270;
  --color-accent:        #F28C28;  /* مالک: فقط fill/tab/قاب تزئینی */
  --color-accent-hover:  #E07A12;
  --color-accent-ink:    #1B1D22;
  --color-accent-text:   #A64F00;  /* لینک/متن نارنجی روی روشن */
  --color-display:       #C25E00;  /* تیتر درشت روی روشن */
  --color-danger:  #B3261E;  --color-success:#1B7A46;  --color-warning:#8A5A00;
}
```

**کنتراست محاسبه‌شده (WCAG؛ آستانه ۴٫۵ متن، ۳ متن درشت و کنترل):**
| جفت | نسبت |
|---|---|
| تیره: متن/bg، متن/surface | ۱۶٫۵ / ۱۵٫۳ |
| تیره: muted/bg، muted/raised | ۶٫۲ / ۵٫۲ |
| تیره: accent/bg، accent/raised | ۷٫۸ / ۶٫۴ |
| تیره: `accent-ink` روی accent | ۷٫۷ |
| تیره: `line-strong`/bg، surface، raised | ۴٫۱ / ۳٫۸ / ۳٫۴ |
| روشن: متن/bg، muted/bg | ۱۵٫۲ / ۵٫۵ |
| روشن: `accent-text` (`#A64F00`)/bg، /surface | ۵٫۱ / ۵٫۴ |
| روشن: `display` (`#C25E00`)/bg (متن درشت ≥ ۳) | ۳٫۹ |
| روشن: `line-strong`/bg، surface | ۳٫۳ / ۳٫۵ |
| روشن: `accent-ink` روی accent | ۶٫۹ |
| روشن: danger / success / warning روی bg | ۵٫۹ / ۴٫۸ / ۵٫۳ |

⚠️ **قانون مهم:** در تم روشن، `#F28C28` روی `#F3F3F3` فقط **۲٫۲:۱** است. پس روی روشن هرگز برای متن، آیکن معنادار، focus ring یا مرز input استفاده نشود؛ فقط برای fill دکمه، tab و قاب تزئینی. وضعیت‌ها **هیچ‌وقت فقط با رنگ** نشان داده نشوند (آیکن + متن).

## ۳. تایپوگرافی (پیشنهاد)
- **فارسی:** Vazirmatn (وزن‌های ۴۰۰/۶۰۰/۸۰۰). **لاتین:** Inter. **کد/شناسه/token/hash:** JetBrains Mono (همیشه LTR).
- هر سه **self-host** در `frontend/public/fonts` (نه CDN)؛ دلیل: پنل داده‌ی حساس دارد و باید بدون اینترنت و بدون ردیابی کار کند. لایسنس‌ها (OFL) را در `docs/third-party-licenses.md` ثبت کن. `font-display: swap`.
- مقیاس: display `56/1.15` وزن ۸۰۰ · h1 `40/1.2` · h2 `28/1.3` · h3 `20/1.4` · body `16/1.7` · small `14/1.6` · caption `12/1.5`.
- **قانون فارسی:** `letter-spacing` روی متن فارسی **همیشه صفر** (فاصله‌گذاری حروف اتصال را می‌شکند). tracking منفی فقط روی تیتر لاتین/عددی display.
- اعداد در متن UI فارسی: ارقام فارسی با `Intl.NumberFormat('fa-IR')`. شناسه/token/hash/کد: لاتین و `dir="ltr"` داخل متن RTL.
- **تاریخ (پیشنهاد):** نمایش شمسی با `Intl.DateTimeFormat('fa-IR-u-ca-persian')`، ذخیره UTC، tooltip با ISO. (بدون dependency)

## ۴. فاصله‌گذاری، شبکه، شکل
- واحد پایه ۴px: `4 8 12 16 24 32 48 64 96`. شبکه‌ی ۱۲ ستونه، `max-width: 1280px`، gutter ۲۴.
- radius: قاب‌ها `2px`؛ input/دکمه `4px`؛ badge/pill `999px` (فقط وضعیت). **هیچ کارتی بزرگ‌تر از ۴px گرد نیست.**
- ضخامت‌ها: قاب و خط‌ها `1.5px`؛ tab `6px` ارتفاع × `40px` عرض.
- سایه: **ندارد.** عمق با `surface-raised` و مرز.
- **RTL:** فقط CSS logical (`margin-inline`, `padding-inline`, `inset-inline-*`, `border-inline-*`). آیکن‌های جهت‌دار (فلش، chevron) آینه شوند.

## ۵. عناصر امضا (هویت)
- **Frame:** مرز `1.5px` به رنگ `--color-line` (در صفحه‌های داده) یا `--color-accent` (سرصفحه/فرم اصلی)، radius ۲px. **Tab:** نوار `accent` روی لبه‌ی پایین، در `inset-inline-start` (آینه‌ی PDF در RTL). در تم روشن tab و قاب accent تزئینی‌اند و متن داخل همیشه `--color-text`.
- **Hairline rule:** خط ۱٫۵px رنگ accent زیر عنوان صفحه، عرض ≈ ۱۸۰px.
- **Icon badge:** دایره‌ی ۴۰px با مرز ۱٫۵px و آیکن ۲۰px (در روشن مرز `accent-text`).
- **Dot cluster:** ۶ نقطه‌ی ۶px به شکل ۳-۲-۱، کنار `inline-end` بالای صفحه، فقط در Login، Dashboard و empty stateها؛ `aria-hidden`.
- **عنوان صفحه:** display `56` در Dashboard/Login؛ در صفحه‌های داده h1 `40` با `--color-display`.
- **Wordmark:** گوشه‌ی بالا در sidebar؛ متن «Company MCP» (**لوگو: باز، بخش ۱۷**).

## ۶. چارچوب اپ (Shell)
- **Sidebar** در `inline-start` (راست)، عرض ۲۶۴px؛ گروه‌بندی: «دانش» (Documents، Departments، Coding Rules)، «دسترسی» (Users، Teams، Agents، Tokens، Admins)، «نظارت» (Audit Log، Search Playground، Dashboard). آیتم فعال: tab کوچک accent + `surface-raised`.
- **Topbar:** عنوان/مسیر، تغییر تم (سه‌حالته: سیستم/روشن/تیره)، منوی Admin (خروج).
- **Breakpoint:** `≥1280` کامل؛ `1024–1279` sidebar آیکنی؛ `<1024` drawer. اولویت desktop؛ موبایل فقط قابل‌استفاده.
- تم: ذخیره‌ی انتخاب در `localStorage` (`company_mcp_theme`: `system|light|dark`)، با اسکریپت inline قبل از اولین paint تا flash رخ ندهد.

## ۷. کامپوننت‌ها
| کامپوننت | مشخصات |
|---|---|
| Button | `primary` (fill accent + `accent-ink`)، `secondary` (outline `line-strong`)، `ghost`، `danger`؛ ارتفاع ۴۰ (۳۲ در جدول)؛ حالت `pending` (غیرفعال + متن «در حال ارسال…») |
| Input/Textarea/Select | مرز `line-strong`، فوکوس: حلقه‌ی ۲px با `accent` (تیره) / `accent-text` (روشن)، offset ۲px؛ پیام خطا زیر فیلد با آیکن |
| Checkbox/Switch/Radio | هدف لمسی ≥ ۴۰px؛ آینه در RTL |
| Table | چگال، header چسبان، hover سطر، انتخاب، مرتب‌سازی، **pagination `limit/offset` با `total`**، skeleton هنگام بارگذاری |
| Frame | همان «کارت»؛ بخش ۵ |
| Status badge | `queued` (muted) · `processing` (accent + آیکن چرخان) · `indexed` (success) · `failed` (danger)؛ همه با آیکن + متن |
| Dialog | تأیید حذف؛ عنوان، پیامد، دکمه‌ی تأیید `danger`؛ Esc و focus trap |
| Toast | `aria-live="polite"`؛ خطا شامل `request_id` |
| FileDropzone | کشیدن/انتخاب؛ نمایش پیشرفت؛ فایل غیرقابل‌index با **دلیل صریح** رد می‌شود؛ فایل تکراری: «از قبل وجود داشت» + لینک سند |
| TokenRevealDialog | مقدار کامل token **فقط یک‌بار**، mono و LTR، دکمه‌ی کپی، هشدار «بعد از بستن دوباره نمایش داده نمی‌شود» |
| IdentifierChip | شناسه/hash/token-prefix، mono، LTR، با کپی |
| DiffView | مقدار قبل/بعد audit؛ فقط فیلدهای تغییرکرده؛ secret هرگز نشان داده نمی‌شود |
| SearchResultItem | عنوان سند، snippet، منبع، رتبه؛ متن LTR/RTL خودکار (`dir="auto"`) |
| ThemeToggle | سه‌حالته با برچسب متنی |

آیکن‌ها: stroke ۱٫۵px، فایل‌های SVG منفرد (مثلاً کپی از Lucide با لایسنس ISC در `frontend/assets/icons`، **بدون dependency npm**). emoji ممنوع.

## ۸. فرم‌ها و Idempotency در UI
- هر فرم تغییردهنده از composable واحد idempotent ارسال می‌کند؛ دکمه‌ی submit تا پایان درخواست `pending` است؛ بعد از موفقیت کلید جدید. تغییر داده‌ی فرم بعد از خطا کلید جدید می‌سازد.
- پاسخ ۴۰۹ (در حال اجرا): پیام «درخواست قبلی هنوز در حال انجام است» و تلاش مجدد خودکار با `Retry-After`.
- خطاها: `problem+json` → نگاشت `code` به پیام فارسی در یک فایل واحد (`messages/fa.ts`)؛ `request_id` برای پیگیری نمایش داده می‌شود.

## ۹. صفحه‌ها (چیدمان، بدون قابلیت اضافه)
| صفحه | چیدمان |
|---|---|
| Login | قاب accent وسط-راست، عنوان display، dot cluster؛ فقط username/password |
| Dashboard | سه Frame: تعداد سند هر بخش، وضعیت ingestion، آخرین رویدادهای audit |
| Documents | تب بخش (۴ بخش اسنادی) → Table + دکمه‌ی آپلود (Dropzone) + جزئیات (متادیتا، tag، جایگزینی، reindex، حذف) |
| Departments | فقط‌خواندنی؛ ۵ بخش و تعداد |
| Users / Teams / Agents | CRUD با Table + فرم در Dialog/صفحه |
| Tokens | زیر هر کاربر؛ ساخت → TokenRevealDialog؛ scope بخش‌ها (چک‌باکس)؛ ابطال |
| Coding Rules | تب سطح (company/team/user/agent) → Table؛ فرم: `key`، عنوان، متن؛ هشدار «هم‌پوشانی احتمالی» هنگام ذخیره |
| Admins | CRUD |
| Audit Log | فقط خواندن؛ فیلتر (بازه، admin، عملیات، موجودیت)؛ DiffView |
| Search Playground | فیلد سؤال + انتخاب بخش → SearchResultItem |
هیچ صفحه/قابلیتی خارج از این فهرست اضافه نشود.

## ۱۰. حالت‌ها
- **Loading:** skeleton هم‌شکل محتوا (نه فقط spinner).
- **Empty:** پیام کوتاه + دکمه‌ی اقدام + dot cluster. «داده‌ی شرکت وجود ندارد» **خطا نیست**.
- **Error:** پیام فارسی + `request_id` + دکمه‌ی تلاش مجدد.
- **Forbidden/۴۰۱:** هدایت به Login.

## ۱۱. حرکت
`120–180ms` با `ease-out` برای hover/فوکوس/باز شدن dialog؛ ورود سرصفحه‌ی صفحه یک‌بار `240ms` (tab از `inline-start` کشیده می‌شود). `prefers-reduced-motion: reduce` → همه‌ی حرکت‌ها حذف. هیچ parallax یا انیمیشن مداوم (جز آیکن `processing`).

## ۱۲. دسترسی
کنتراست طبق بخش ۲؛ فوکوس همیشه دیده شود؛ همه‌ی کنترل‌ها با کیبورد؛ `label` برای هر فیلد؛ هدف لمسی ≥ ۴۰px؛ toast با `aria-live`؛ جدول با `scope` و `caption`؛ `lang="fa" dir="rtl"` روی `<html>` و `dir` صریح برای بلوک‌های LTR.

## ۱۳. پیاده‌سازی (پیشنهاد، ADR-011 لازم)
CSS خالص با CSS variables و `<style scoped>`؛ **بدون UI kit و بدون Tailwind** (وابستگی کم، اختصاصی بودن)؛ state با composableهای Nuxt (بدون Pinia مگر نیاز ثابت‌شده)؛ متن‌ها در یک فایل `messages/fa.ts`؛ client API از OpenAPI تولید می‌شود (نوشتن دستی نوع ممنوع).

## ۱۴. ساختار فایل‌های فرانت
`frontend/assets/styles/{tokens.css,base.css,typography.css}` · `frontend/components/ui/*` (کامپوننت‌های بخش ۷) · `frontend/components/signature/{Frame,DotCluster,IconBadge,HairlineRule}.vue` · `frontend/composables/{useIdempotentRequest,useTheme}.ts` · `frontend/messages/fa.ts`.

## ۱۵. چک‌لیست پذیرش UI (برای verifier)
- [ ] هر دو تم برای همه‌ی صفحه‌ها بررسی شده؛ جدول کنتراست بخش ۲ رعایت شده.
- [ ] در تم روشن هیچ متن/آیکن معنادار/focus با `#F28C28` نیست.
- [ ] همه‌ی مارجین/پدینگ‌ها logical؛ آینه‌ی آیکن‌های جهت‌دار؛ `letter-spacing` فارسی صفر.
- [ ] هر صفحه loading/empty/error دارد؛ وضعیت‌ها فقط با رنگ نیستند.
- [ ] هر فرم تغییردهنده idempotent است و دکمه‌اش pending می‌شود.
- [ ] فونت‌ها self-host؛ هیچ درخواست خارجی (CDN/فونت/آنالیتیکس).
- [ ] هیچ مورد ممنوع بخش ۱ (گرادیان، blur، سایه‌ی بزرگ، emoji، …) وجود ندارد.
- [ ] هیچ صفحه/قابلیت خارج از بخش ۹.

## ۱۶. ارتباط با مستندات دیگر
`PROJECT_PROMPT.md` §۵ و §۲ (UI)، `AGENTS.md` (قاعده‌ی خواندن این فایل قبل از هر تسک UI)، و `docs/design-usage-guide.md` (راهنمای استفاده؛ agent بعد از تأیید این فایل می‌نویسد).

## ۱۷. نیاز به تأیید مالک
1. **لوگو/wordmark:** «Company MCP» متنی، یا نشان MIM CODES؟ (فایل لوگو در دست من نیست.)
2. تاریخ **شمسی** با ارقام فارسی (بخش ۳).
3. فونت‌های Vazirmatn/Inter/JetBrains Mono و **self-host**.
4. **بدون UI kit و Tailwind** (بخش ۱۳).
5. رنگ‌های ثانویه (surface، line، success، danger، warning) و `#C25E00`/`#A64F00` برای تم روشن.
