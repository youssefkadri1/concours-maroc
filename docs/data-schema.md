# مخطط البيانات — Concours Maroc

## الملفات

| الملف | الدور |
|---|---|
| `public/jobs.json` | البيانات المنشورة: `{updated_at, jobs[]}`. `updated_at` هو وقت آخر جلب ناجح (`null` قبل أول جلب). |
| `public/data-status.json` | حالة كل مصدر: آخر محاولة/نجاح/خطأ، عدد العناصر، حالة robots.txt. بلا أسرار. |
| `data/review.json` | عناصر ناقصة جوهرية بانتظار المراجعة اليدوية. **غير منشورة** (خارج `public/`). |
| `data/social-drafts.md` | مسودات منشورات للمعاينة فقط. **لا نشر تلقائي أبداً.** |
| `scripts/sources.json` | تعريف المصادر. المفعّل فقط يُجلب. |

## مخطط `job`

كل الحقول اختيارية (`null` أو `[]`) عدا الأساسي: `id`, `slug`, `title`,
`deadline`, `source_url`, `status`. لا يُخمَّن أي حقل: ما لم يذكره المصدر
يبقى فارغاً.

| الحقل | النوع | ملاحظات |
|---|---|---|
| `id` | string | بصمة ثابتة: أول 16 حرفاً من SHA-256 لرابط المصدر المنظّف (بلا تتبّع/جزء `#`). |
| `slug` | string | لاتيني آمن من العنوان؛ يُضاف hash قصير عند التعارض أو قصر العنوان اللاتيني. ثابت بعد الإنشاء. |
| `title` | string | عنوان المباراة كما في المصدر. |
| `organization` | string\|null | الجهة المنظمة. |
| `positions` | int\|null | عدد المناصب (`N postes/poste`). |
| `grade` | string\|null | الدرجة/الإطار. |
| `scale` | int\|null | السلم (échelle). |
| `specialties` | string[] | التخصصات. |
| `diplomas` | string[] | الشواهد المطلوبة. |
| `conditions` | string\|null | شروط الترشيح. |
| `age_min` / `age_max` | int\|null | حدود السن. |
| `city` / `region` | string\|null | المدينة/الجهة. |
| `sector` | string\|null | القطاع (من فئة المصدر). |
| `category` | string\|null | صنف المصدر (مصالح الدولة، الجماعات الترابية، المؤسسات العمومية…). |
| `published_at` | date\|null | تاريخ النشر إن ذكره المصدر. |
| `deadline` | date/datetime | آخر أجل لإيداع الترشيحات، كما نشره المصدر (توقيت محلي). |
| `exam_date` | date\|null | تاريخ المباراة إن ذُكر. |
| `documents` | string[] | الوثائق المطلوبة. |
| `apply_method` | string\|null | طريقة الترشيح. |
| `official_url` | string | رابط الإعلان الرسمي. |
| `pdf_url` | string\|null | رابط قرار/إعلان PDF إن وُجد في البطاقة. |
| `source_url` | string | رابط صفحة التفاصيل عند المصدر (أساس `id`). |
| `source_name` | string | اسم المصدر (مثلاً `emploi-public.ma`). |
| `status` | `active`\|`expired`\|`cancelled` | منتهية الأجل تُؤرشف ولا تُحذف فوراً. |
| `first_seen_at` / `last_seen_at` | datetime | أول/آخر ظهور في الجلب. |
| `last_verified_at` | datetime | آخر تحقق ناجح من وجود الإعلان عند المصدر. |
| `history` | object[] | `{at, type, old, new}` — الأنواع: `first_seen`, `deadline_changed` (تمديد/تعديل أجل), `title_changed`, `positions_changed`, `cancelled`, `expired`, `reactivated`. |

الترتيب في `jobs.json`: النشطة أولاً، ثم حسب الأجل، ثم العنوان.

## قواعد الجلب والأتمتة (`scripts/update_jobs.py`)

- **المصادر مستقلة**: فشل مصدر لا يمسح البيانات ولا يوقف الباقي؛ تبقى آخر
  نسخة سليمة، والكتابة ذرية (ملف مؤقت + `os.replace`).
- **robots.txt**: يُجلب ويُحترم (`urllib.robotparser`). إن تعذّر جلبه
  (timeout/خطأ شبكة) يُسجَّل ذلك في `data-status.json` ويستمر الجلب بحذر
  على الصفحات العامة فقط وبمعدل منخفض — مبرر القرار: صفحات عمومية، بلا
  أي تجاوز تقني، وUser-Agent معرّف بوضوح، وأي رد 403/429 يوقف المصدر
  فوراً. غياب robots.txt (404) يعني لا قيود حسب المعيار. ما يمنعه
  robots.txt لا يُجلب.
- **لا تجاوز أبداً**: لا CAPTCHA، لا تسجيل دخول، لا التحايل على الحظر.
- **الأدب مع المصدر**: User-Agent
  `ConcoursMarocBot/1.0 (+https://github.com/youssefkadri1/concours-maroc)`،
  مهلة 20 ثانية، إعادة محاولة مرتين مع backoff، تأخير ≥ ثانيتين بين
  الطلبات، حد 5 صفحات لكل فئة، والتوقف عند صفحة بلا عناصر جديدة.
- **العناصر الناقصة** (بلا عنوان/أجل/رابط) تذهب إلى `data/review.json`
  ولا تُنشر. فشل التحقق الاختياري من رابط لا يحذف إعلاناً.
- **الـ parser عام** قائم على الروابط/النص (`html.parser`) لا على كلاسات
  CSS مفترضة: رابط تفاصيل = مسار فيه `concours/annonce/emploi/recrutement`
  مع رقم أو `detail/show/view/fiche` (تُستبعد صفحات القوائم والبحث
  والترقيم). تقسيم البطاقة: إن وُجد heading بين رابط التفاصيل السابق
  وهذا الرابط فالبطاقة من الـ heading حتى الرابط (حقول ثم «Annonce» في
  الأخير، كما في emploi-public)؛ وإلا فالبطاقة من الرابط حتى الـ heading
  التالي/رابط تفاصيل مختلف (العنوان نفسه رابط). إن كان نص الرابط عاماً
  («Annonce») فالعنوان هو أقرب heading قبله.
- خيارات CLI: `--dry-run`، `--source NAME`، `--max-pages N`، `--delay S`،
  و`--offline-fixture PATH` لاختبار الـ parser دون شبكة (يطبع JSON فقط
  ولا يكتب شيئاً، فلا تتلوث `public/` ببيانات اختبار).

## توليد الصفحات (`scripts/generate_pages.py`)

- صفحة عربية RTL لكل job في `public/concours/<slug>/index.html` — حتى
  المنتهية/الملغاة مع بيان حالتها. تُحذف مجلدات الـ slugs البائدة فقط
  داخل `public/concours/`.
- تعرض الحقول المتوفرة فقط، عداداً تنازلياً، مشاركة
  WhatsApp/Telegram/Facebook بروابط رسمية، ملف ICS عبر Blob، مباريات
  مشابهة (نفس المؤسسة/التخصص)، الرابط الرسمي وآخر تحقق.
- **المفضلة**: `localStorage` بالمفتاح **`cm_favorites`** (قائمة slugs) —
  نفس المفتاح الذي يجب أن يستعمله الفرونت-إند.
- **SEO**: canonical على
  `https://concours-maroc.kadri-y657.workers.dev/concours/<slug>/`،
  meta/OG، BreadcrumbList JSON-LD دائماً، وJobPosting JSON-LD **فقط**
  عندما `status=active` والأجل مستقبلي والحقول الأساسية متوفرة
  (`validThrough`=الأجل، `datePosted`=تاريخ النشر أو أول ظهور). يختفي
  تلقائياً عند الانتهاء/الإلغاء.
- يولّد أيضاً `public/sitemap.xml` (الرئيسية + `/about/ /privacy/
  /terms/ /contact/ /academy/ /tools/` + كل concours) و`public/robots.txt`.
- قابل للتشغيل وحده مع `--jobs`/`--out` للاختبار خارج `public/`.

## مصادر مستقبلية

`scripts/sources.json` يذكر مرشحين مستقبليين بـ `enabled: false`. هم **غير
مجرّبين** ولا يُدّعى أنهم يعملون. قبل تفعيل أي مصدر: التحقق من شروط
الاستعمال وrobots.txt، وتأكيد بنية روابط القوائم يدوياً، وكتابة/ضبط parser.
