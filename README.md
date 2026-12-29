# Concours Maroc — مباريات التوظيف بالمغرب

منصة مغربية مستقلة لمباريات التوظيف وفرص العمل والتكوين والتوجيه المهني.
موقع ثابت (Static) يعمل على Cloudflare Workers Static Assets، ويُحدَّث تلقائياً
عبر GitHub Actions — دون VPS ودون أي تكلفة في المرحلة الحالية.

- **الموقع**: https://concours-maroc.kadri-y657.workers.dev
- **المستودع**: https://github.com/youssefkadri1/concours-maroc
- **تنبيه**: موقع مستقل، غير تابع لأي جهة حكومية. المعلومات تُجمع من المصادر
  الرسمية مع رابط المصدر الأصلي في كل إعلان، ويجب دائماً التحقق من الإعلان
  الرسمي قبل الترشيح.

## ما يعمل حالياً

- واجهة عربية RTL (افتراضياً) مع تبديل فرنسي LTR، وضع ليلي/نهاري محفوظ،
  تصميم Mobile First وقائمة سفلية للهاتف، شعار وFavicon أصليان (SVG).
- بحث وتصفية بالعربية والفرنسية مع تطبيع عربي ومرادفات
  (ماستر/Master/Bac+5، إجازة/Licence/Bac+3، تقني متخصص/Technicien spécialisé…).
- إحصائيات وأقسام محسوبة من البيانات الحقيقية فقط (أحدث، تنتهي قريباً،
  آجال اليوم/الأسبوع، مؤسسات توظّف، تصنيفات، تقويم آجال). لا إحصائيات وهمية.
- مفضلة محلية (`localStorage`، مفتاح `cm_favorites`) تعمل في الرئيسية وصفحات التفاصيل.
- أداة «شنو نقدر ندوز بالشهادة ديالي؟» بقواعد محلية وتصنيف ثلاثي مع أسباب،
  دون ادعاء ضمان القبول، ودون تخمين شروط غير موجودة في البيانات.
- صفحة تفاصيل مستقلة لكل مباراة (`/concours/<slug>/`) مولّدة آلياً مع SEO
  (canonical, Open Graph, Breadcrumbs, JobPosting للمباريات النشطة المؤهلة فقط)،
  عداد تنازلي، مشاركة WhatsApp/Telegram/Facebook، وإضافة للتقويم (ICS).
- جلب تلقائي كل 3 ساعات من المصادر الرسمية المفعّلة في `scripts/sources.json`
  (حالياً emploi-public.ma بفئاته الثلاث) عبر GitHub Actions، مع منع التكرار،
  كشف التمديد/الإلغاء، الأرشفة عند الانتهاء، سجل تعديلات، ومراجعة يدوية
  للعناصر غير المؤكدة (`data/review.json`، غير منشور).
- أكاديمية تحضير: QCM أصلي (50 سؤالاً) مع توقيت وتصحيح وشرح ومراجعة أخطاء
  وتتبع محلي وسؤال اليوم.
- أدوات محلية تعمل في المتصفح فقط: حساب العمر، عدّ تنازلي لأجل، قائمة وثائق،
  منشئ CV عربي/فرنسي (طباعة/PDF من المتصفح)، رسالة تحفيزية وطلب خطي،
  تصغير/ضغط صور عبر Canvas. الوثائق الشخصية لا تُرفع إلى أي خادم.
- PWA: `manifest.webmanifest` + Service Worker (هيكل الموقع وآخر بيانات
  محفوظة دون اتصال، مع إظهار تاريخ آخر تحديث).
- صفحات: من نحن، الخصوصية، شروط الاستخدام، اتصل بنا/الإبلاغ عن خطأ
  (عبر GitHub Issues).

## البنية

```
public/                  # ما يُنشر على Cloudflare (Static Assets)
  index.html             # الصفحة الرئيسية
  assets/css|js|img/     # الأنماط والسكربتات والشعار
  academy/ tools/        # الأكاديمية والأدوات
  about/ privacy/ terms/ contact/
  concours/<slug>/       # صفحات تفاصيل مولّدة (عند وجود بيانات)
  jobs.json              # البيانات المنشورة {updated_at, jobs[]}
  data-status.json       # حالة آخر جلب لكل مصدر
  sitemap.xml robots.txt manifest.webmanifest sw.js favicon.svg
scripts/
  sources.json           # تعريف المصادر (المفعّل منها فقط يُجلب)
  update_jobs.py         # الجلب والدمج والتحقق (Python stdlib فقط)
  generate_pages.py      # توليد صفحات التفاصيل وsitemap وrobots
  social_preview.py      # مسودات منشورات للمعاينة فقط (لا نشر خارجي)
data/                    # غير منشور: review.json, social-drafts.md
tests/                   # اختبارات parser وتوليد الصفحات (fixture اصطناعي)
docs/data-schema.md      # مخطط بيانات المباراة
.github/workflows/       # update-jobs.yml (كل 3 ساعات) + ci.yml
wrangler.jsonc           # إعداد Cloudflare (assets = ./public)
```

> ملاحظة: يوجد أيضاً `public/wrangler.jsonc` من الإعداد الأولي؛ تُرك كما هو
> حفاظاً على الربط الحالي بين GitHub وCloudflare، والإعداد القياسي في الجذر.

## التشغيل المحلي

```bash
python3 -m http.server 8000 --directory public
# ثم افتح http://localhost:8000
```

## تحديث البيانات يدوياً

```bash
python3 scripts/update_jobs.py            # جلب حقيقي من المصادر المفعّلة
python3 scripts/update_jobs.py --dry-run  # معاينة دون كتابة
python3 scripts/generate_pages.py         # إعادة توليد الصفحات وsitemap
python3 scripts/social_preview.py         # مسودات منشورات (معاينة فقط)
```

الجلب يحترم `robots.txt` عند إمكان جلبه، يستخدم User-Agent معرّفاً
(`ConcoursMarocBot/1.0`)، تأخيراً بين الطلبات، وإعادة محاولة محدودة،
ولا يتجاوز أي CAPTCHA أو تسجيل دخول. فشل مصدر لا يمسح البيانات السابقة.

## الاختبارات

```bash
python3 -m unittest discover -s tests -v
node --check public/assets/js/app.js   # وكل ملفات JS
```

## التكاليف

صفر حالياً: GitHub (مستودع + Actions ضمن الحدود المجانية)،
Cloudflare Workers Static Assets (الخطة المجانية). لا دومين مدفوع،
لا VPS، لا API مدفوعة. الإعلانات والتحليلات معطّلة افتراضياً في
`public/assets/js/config.js` ولا تُفعَّل إلا بموافقة صاحب المشروع.

## خطوات لاحقة بيد صاحب المشروع (من الهاتف)

هذه لا تُنفَّذ تلقائياً وتحتاج حسابات/موافقات شخصية:

1. **Google Search Console**: إضافة الموقع والتحقق منه وإرسال `sitemap.xml`.
2. **Cloudflare Web Analytics**: تفعيله من لوحة Cloudflare إن رغبت في إحصائيات زيارات.
3. **Google AdSense**: بعد نمو الزيارات واستيفاء الشروط؛ تفعيله في `config.js`.
4. **Telegram**: إنشاء قناة وبوت للتنبيهات (يحتاج token يُحفظ كـ Secret في GitHub).
5. **دومين خاص** (اختياري ومدفوع): ربطه من لوحة Cloudflare.

راجع `PROJECT_STATUS.md` لحالة المشروع الصادقة وما تبقّى.
