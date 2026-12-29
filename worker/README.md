# Worker جلب emploi-public.ma — منشور ومختبر، المخرج محجوب أيضاً

## لماذا
emploi-public.ma لا يجيب من GitHub Actions (timeout، حجب نطاقات IP)،
لكنه يفتح فوراً من شبكات أخرى (تحقق متصفح سحابي 2026-12-29:
1.074 نتيجة، روابط `/fr/concours/details/<uuid>`).
هذا الـWorker يجلب صفحة قائمة واحدة ثابتة لكل فئة ويرجع HTML الخام
إلى GitHub Actions، الذي يحلّله بالكود الحالي المختبر ويدمجه في
`jobs.json`. لا تحليل داخل الـWorker (حد CPU المجاني 10ms).

## الحماية المدمجة
- قائمة سماح صلبة: 3 روابط فئات ثابتة فقط، لا بارامتر URL حر
  (ليس open proxy)، GET فقط.
- سرّ مشترك إلزامي في ترويسة `x-fetch-token` (Secret في Cloudflare
  وGitHub Secrets بنفس الاسم `FETCH_TOKEN`).
- User-Agent صادق يعرّف بالمشروع، لا كوكيز، لا تمرير ترويسات.
- Placement Hint قرب `www.emploi-public.ma`.

## اختبار قبل أي نشر (دون حساب)
Cloudflare Workers Playground (لا مصادقة): الصق مقتطف جلب صفحة واحدة
وتحقق `status: 200` ووجود `/fr/concours/details/` في المحتوى.
ملاحظة: Playground يثبت مخرج Cloudflare من أقرب مركز لمتصفحك فقط.

## تفعيل المالك من الهاتف (~10 دقائق، مرة واحدة)
1. dash.cloudflare.com ← Workers & Pages ← Create application ←
   GitHub (Workers Builds) ← تفويض على مستودع `concours-maroc` وحده
   ← Root directory = `worker` ← أمر النشر الافتراضي
   `npx wrangler deploy` ← Save and Deploy.
2. توليد سرّ طويل من مدير كلمات مرور الهاتف (لا يمر عبر المحادثة)
   ولصقه مرتين بنفس الاسم `FETCH_TOKEN`:
   - الـWorker: Settings ← Variables and Secrets ← Add ← Secret.
   - GitHub: Repo Settings ← Secrets and variables ← Actions ←
     New repository secret.
3. إعلام المساعد بالنشر ليضيف خطوة الجلب في Actions خلف مفتاح
   تفعيل، ثم تشغيل يدوي والتحقق: 200 لكل فئة، عناصر معقولة،
   CPU بعيد عن 10ms. تشغيل ثانٍ للتأكد من الاستقرار.
4. تفعيل الجدولة كل 3 ساعات ومراقبة 24–48 ساعة.
5. التراجع: تعطيل خطوة Actions أو حذف الـWorker — الموقع لا يتأثر.

## حدود الخطة المجانية (وثائق Cloudflare 2026-12-22)
طلبات 100,000/يوم (استهلاكنا 24/يوم)، CPU ‏10ms/استدعاء
(تمرير streaming ≈ لا شيء)، 50 subrequest/استدعاء (نستعمل 1).

## تنبيهات قبل التفعيل
- قراءة robots.txt للبوابة من المتصفح والالتزام به إن وجد.
- الإشعار القانوني للبوابة يقيّد إعادة الإنتاج: ننشر بيانات وصفية
  واقعية فقط (عنوان/جهة/مناصب/أجل) مع رابط المصدر، دون نصوص
  تفاصيل أو صور أو PDF. الأفضل مراسلة emploi-public@mmsp.gov.ma
  لطلب إذن أو تغذية بيانات.
- إن ظهر 403/CAPTCHA من مخرج Cloudflare: التوقف، لا التفاف.

## نتيجة التفعيل الفعلي 2026-12-29
نُشر الـWorker باسم `concours-maroc-fetch` على حساب المالك عبر Cloudflare
المرتبط، وفُعّل مسار workers.dev واختُبر: المسارات غير المصرحة ترد
401/404 فوراً (الـWorker يعمل)، لكن الجلب المصرح للفئات الثلاث أعاد
522 بعد ~20 ثانية، مع Placement Hint وبدونه. أي أن مخرج Cloudflare
محجوب/منتهي المهلة أيضاً من emploi-public، كGitHub Actions. عُطّل
مسار workers.dev بعد الاختبار ودُوّر السرّ. إعادة المحاولة ممكنة لاحقاً
بتفعيل المسار فقط إن تغير الحجب؛ البدائل: مراسلة
emploi-public@mmsp.gov.ma لطلب تغذية/إذن، أو مصدر ثانوي مرخص بقرار
المالك، أو جلب متصفح مجدول كجسر مؤقت.
