/* Concours Maroc — Tools
   كل الأدوات تعمل محلياً في المتصفح: لا خادم، لا مكتبات خارجية.
   مدخلات المستخدم تُعرض دائماً عبر textContent فقط. */
(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  /* ---------- الوضع الليلي (cm_theme) ---------- */
  var themeBtn = $("themeToggle");
  function currentTheme() {
    var saved = null;
    try { saved = localStorage.getItem("cm_theme"); } catch (e) {}
    if (saved === "dark" || saved === "light") return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function paintThemeBtn() {
    themeBtn.textContent = currentTheme() === "dark" ? "☀️ الوضع النهاري" : "🌙 الوضع الليلي";
  }
  themeBtn.addEventListener("click", function () {
    var next = currentTheme() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("cm_theme", next); } catch (e) {}
    paintThemeBtn();
  });
  paintThemeBtn();

  var logo = $("brandLogo");
  if (logo) logo.addEventListener("error", function () { logo.style.display = "none"; });

  /* طباعة معزولة لقسم واحد */
  function printSection(name) {
    document.body.dataset.print = name;
    window.print();
  }
  window.addEventListener("afterprint", function () { delete document.body.dataset.print; });

  /* ================= 1) حساب العمر ================= */
  (function age() {
    var today = new Date();
    var iso = today.getFullYear() + "-" +
      String(today.getMonth() + 1).padStart(2, "0") + "-" +
      String(today.getDate()).padStart(2, "0");
    $("atDate").value = iso;
    $("ageBtn").addEventListener("click", function () {
      var box = $("ageResult");
      box.replaceChildren();
      var b = $("birthDate").value, a = $("atDate").value;
      if (!b || !a) { box.appendChild(el("span", "error-msg", "أدخل تاريخ الميلاد والتاريخ المرجعي أولاً.")); return; }
      var birth = new Date(b + "T00:00:00"), at = new Date(a + "T00:00:00");
      if (isNaN(birth) || isNaN(at)) { box.appendChild(el("span", "error-msg", "تاريخ غير صالح.")); return; }
      if (at < birth) { box.appendChild(el("span", "error-msg", "التاريخ المرجعي قبل تاريخ الميلاد! تحقّق من التواريخ.")); return; }
      var years = at.getFullYear() - birth.getFullYear();
      var months = at.getMonth() - birth.getMonth();
      var days = at.getDate() - birth.getDate();
      if (days < 0) {
        months--;
        var prevMonthDays = new Date(at.getFullYear(), at.getMonth(), 0).getDate();
        days += prevMonthDays;
      }
      if (months < 0) { years--; months += 12; }
      var totalDays = Math.round((at - birth) / 86400000);
      var p = el("p");
      p.appendChild(document.createTextNode("العمر عند " + at.toLocaleDateString("ar-MA") + ": "));
      p.appendChild(el("span", "big-num", years + " سنة"));
      p.appendChild(document.createTextNode(" و" + months + " شهر و" + days + " يوم."));
      box.appendChild(p);
      box.appendChild(el("p", "muted", "المجموع: " + totalDays.toLocaleString("ar-MA") + " يوم منذ الولادة. قارن هذا العمر مع شرط السنّ كما هو مكتوب حرفياً في إعلان المباراة (بعض الإعلانات تحتسب العمر عند تاريخ محدد)."));
    });
  })();

  /* ================= 2) العدّ التنازلي ================= */
  (function deadline() {
    var timerId = null;
    function stop() {
      if (timerId) clearInterval(timerId);
      timerId = null;
      $("deadlineStopBtn").disabled = true;
    }
    function tick(target) {
      var box = $("deadlineResult");
      var diff = target - Date.now();
      box.replaceChildren();
      if (diff <= 0) {
        box.appendChild(el("p", "error-msg", "⏰ انتهى الأجل! الوقت المستهدف قد مرّ."));
        stop();
        return;
      }
      var sec = Math.floor(diff / 1000);
      var d = Math.floor(sec / 86400);
      var h = Math.floor((sec % 86400) / 3600);
      var m = Math.floor((sec % 3600) / 60);
      var s = sec % 60;
      var p = el("p");
      p.appendChild(document.createTextNode("المتبقّي: "));
      p.appendChild(el("span", "big-num", d + " يوم"));
      p.appendChild(document.createTextNode(" و" + h + " ساعة و" + m + " دقيقة و" + s + " ثانية."));
      box.appendChild(p);
      box.appendChild(el("p", "muted", "الأجل: " + target.toLocaleString("ar-MA") + ". لا تنتظر الساعات الأخيرة: الإيداع المبكر يحميك من الأعطال والازدحام."));
    }
    $("deadlineBtn").addEventListener("click", function () {
      var v = $("deadlineInput").value;
      var box = $("deadlineResult");
      if (!v) { box.replaceChildren(el("span", "error-msg", "اختر التاريخ والوقت المستهدف أولاً.")); return; }
      var target = new Date(v);
      if (isNaN(target)) { box.replaceChildren(el("span", "error-msg", "تاريخ غير صالح.")); return; }
      stop();
      $("deadlineStopBtn").disabled = false;
      tick(target);
      if (target > Date.now()) timerId = setInterval(function () { tick(target); }, 1000);
    });
    $("deadlineStopBtn").addEventListener("click", function () {
      stop();
      $("deadlineResult").replaceChildren(el("p", "muted", "توقّف العدّ التنازلي."));
    });
  })();

  /* ================= 3) قائمة الوثائق ================= */
  (function docs() {
    var DEFAULTS = [
      "نسخة من بطاقة التعريف الوطنية",
      "نسخة من الشهادة أو الدبلوم المطلوب",
      "بيان النقط أو كشف الدرجات",
      "سيرة ذاتية محدَّثة (CV)",
      "طلب خطي موقَّع",
      "رسالة تحفيزية",
      "صورة شمسية حديثة",
      "ظرف متنبَّر يحمل اسمك وعنوانك (إن طُلب)"
    ];
    var items = null;
    try { items = JSON.parse(localStorage.getItem("cm_docs") || "null"); } catch (e) {}
    if (!Array.isArray(items) || !items.length) {
      items = DEFAULTS.map(function (t) { return { text: t, done: false }; });
    }
    function save() { try { localStorage.setItem("cm_docs", JSON.stringify(items)); } catch (e) {} }
    function render() {
      var list = $("docsList");
      list.replaceChildren();
      items.forEach(function (item, i) {
        var row = el("div", "doc-item" + (item.done ? " done" : ""));
        var cb = document.createElement("input");
        cb.type = "checkbox";
        cb.id = "doc-" + i;
        cb.checked = !!item.done;
        cb.addEventListener("change", function () { item.done = cb.checked; save(); render(); });
        var label = el("label", null, item.text);
        label.htmlFor = cb.id;
        var del = el("button", "doc-del", "🗑️");
        del.type = "button";
        del.setAttribute("aria-label", "حذف: " + item.text);
        del.addEventListener("click", function () { items.splice(i, 1); save(); render(); });
        row.appendChild(cb); row.appendChild(label); row.appendChild(del);
        list.appendChild(row);
      });
      var done = items.filter(function (x) { return x.done; }).length;
      var pct = items.length ? Math.round((done / items.length) * 100) : 0;
      $("docsProgressFill").style.width = pct + "%";
      $("docsProgressBar").setAttribute("aria-valuenow", String(pct));
      $("docsProgressText").textContent = items.length
        ? "جهّزت " + done + " من " + items.length + " وثيقة (" + pct + "٪)." + (done === items.length ? " 🎉 ملفّك جاهز من حيث القائمة — راجعه مرة أخيرة قبل الإيداع." : "")
        : "القائمة فارغة. أضف وثائقك أو استعد القائمة الافتراضية.";
    }
    function add() {
      var input = $("newDocInput");
      var text = input.value.trim();
      if (!text) return;
      items.push({ text: text, done: false });
      input.value = "";
      save(); render();
      input.focus();
    }
    $("addDocBtn").addEventListener("click", add);
    $("newDocInput").addEventListener("keydown", function (e) { if (e.key === "Enter") add(); });
    $("resetDocsBtn").addEventListener("click", function () {
      items = DEFAULTS.map(function (t) { return { text: t, done: false }; });
      save(); render();
    });
    $("printDocsBtn").addEventListener("click", function () { printSection("docs"); });
    render();
  })();

  /* ================= 4) منشئ CV ================= */
  (function cv() {
    var LABELS = {
      ar: { summary: "نبذة مختصرة", experience: "الخبرة المهنية", education: "التعليم والشهادات",
            skills: "المهارات", languages: "اللغات", name: "الاسم الكامل", role: "المهنة / المنصب المستهدف" },
      fr: { summary: "Profil", experience: "Expérience professionnelle", education: "Formation",
            skills: "Compétences", languages: "Langues", name: "Nom complet", role: "Poste visé" }
    };
    function lines(id) {
      return $(id).value.split("\n").map(function (s) { return s.trim(); }).filter(Boolean);
    }
    function section(preview, title, contentLines, asList) {
      if (!contentLines.length) return;
      preview.appendChild(el("h4", null, title));
      if (asList) {
        var ul = el("ul");
        contentLines.forEach(function (l) { ul.appendChild(el("li", null, l)); });
        preview.appendChild(ul);
      } else {
        contentLines.forEach(function (l) { preview.appendChild(el("p", null, l)); });
      }
    }
    function render() {
      var lang = $("cvLang").value;
      var L = LABELS[lang];
      var preview = $("cvPreview");
      preview.dir = lang === "fr" ? "ltr" : "rtl";
      preview.lang = lang;
      preview.replaceChildren();
      var name = $("cvName").value.trim();
      var role = $("cvRole").value.trim();
      var contact = $("cvContact").value.trim();
      var h = el("h3", name ? null : "cv-placeholder", name || L.name);
      preview.appendChild(h);
      preview.appendChild(el("p", "cv-role" + (role ? "" : " cv-placeholder"), role || L.role));
      preview.appendChild(el("p", "cv-contact" + (contact ? "" : " cv-placeholder"),
        contact || (lang === "fr" ? "Téléphone • Email • Ville" : "الهاتف • البريد الإلكتروني • المدينة")));
      section(preview, L.summary, lines("cvSummary"), false);
      section(preview, L.experience, lines("cvExperience"), true);
      section(preview, L.education, lines("cvEducation"), true);
      section(preview, L.skills, lines("cvSkills"), true);
      section(preview, L.languages, lines("cvLanguages"), true);
      if (!$("cvSummary").value.trim() && !$("cvExperience").value.trim() &&
          !$("cvEducation").value.trim() && !$("cvSkills").value.trim() && !$("cvLanguages").value.trim()) {
        preview.appendChild(el("p", "cv-placeholder",
          lang === "fr" ? "Remplissez les champs : l'aperçu se met à jour en direct."
                        : "املأ الحقول وستظهر أقسام سيرتك الذاتية هنا مباشرة."));
      }
    }
    ["cvLang", "cvName", "cvRole", "cvContact", "cvSummary", "cvExperience", "cvEducation", "cvSkills", "cvLanguages"]
      .forEach(function (id) { $(id).addEventListener("input", render); $(id).addEventListener("change", render); });
    $("printCvBtn").addEventListener("click", function () { printSection("cv"); });
    render();
  })();

  /* ================= 5) رسالة تحفيزية / طلب خطي ================= */
  (function letter() {
    function val(id, fallback) {
      var v = $(id).value.trim();
      return v || fallback;
    }
    function todayAr() {
      return new Date().toLocaleDateString("ar-MA", { day: "numeric", month: "long", year: "numeric" });
    }
    function todayFr() {
      return new Date().toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
    }
    function generate() {
      var type = $("letterType").value;
      var lang = $("letterLang").value;
      var text = "";
      if (lang === "ar") {
        var name = val("letterName", "[الاسم الكامل]");
        var city = val("letterCity", "[المدينة]");
        var org = val("letterOrg", "[المؤسسة]");
        var pos = val("letterPosition", "[المنصب / المباراة]");
        var profile = val("letterProfile", "[شهادتك أو خبرتك]");
        var contact = val("letterContact", "[الهاتف • البريد الإلكتروني]");
        var head = name + "\n" + contact + "\n\n" + city + "، في " + todayAr() + "\n\nإلى السيد(ة) مدير(ة) " + org + "\n\n";
        if (type === "motivation") {
          text = head +
            "الموضوع: رسالة تحفيزية للترشيح لمنصب " + pos + "\n\n" +
            "تحية طيبة وبعد،\n\n" +
            "يشرفني أن أتقدّم بترشيحي لمنصب " + pos + " لدى مؤسستكم، لما أعرفه عنها من جدية وحسن تنظيم، ولما أراه في هذا المنصب من فرصة حقيقية للمساهمة بخبرتي وتطويرها.\n\n" +
            "أنا " + profile + "، وقد مكّنتني مساري الدراسي والمهني من اكتساب مهارات في التنظيم والعمل الجماعي واحترام الآجال، وهي صفات أحرص على توظيفها في خدمة مؤسستكم والمرتفقين على حدّ سواء.\n\n" +
            "أبقى رهن إشارتكم لأيّ مقابلة أو معلومات إضافية، وأشكركم على الوقت الذي خصّصتموه لدراسة طلبي.\n\n" +
            "وتفضّلوا، سيدي(تي) المدير(ة)، بقبول أسمى عبارات الاحترام والتقدير.\n\n" +
            "الإمضاء:\n" + name;
        } else {
          text = head +
            "الموضوع: طلب الترشيح لـ" + pos + "\n\n" +
            "تحية طيبة وبعد،\n\n" +
            "أتشرف بأن أطلب من سيادتكم قبول ترشيحي لـ" + pos + " المعلن عنه لدى مؤسستكم. أنا " + profile + "، وأستوفي الشروط المطلوبة كما وردت في الإعلان، وتجدون رفقة هذا الطلب جميع الوثائق المكوّنة لملف الترشيح.\n\n" +
            "ألتزم، في حال قبولي، بأداء مهامي بكل جدية ومسؤولية واحترام للقوانين والأنظمة الجاري بها العمل داخل المؤسسة.\n\n" +
            "وفي انتظار ردّكم، تقبّلوا، سيدي(تي) المدير(ة)، فائق الاحترام والتقدير.\n\n" +
            "الإمضاء:\n" + name;
        }
      } else {
        var fname = val("letterName", "[Nom complet]");
        var fcity = val("letterCity", "[Ville]");
        var forg = val("letterOrg", "[Établissement]");
        var fpos = val("letterPosition", "[poste / concours]");
        var fprofile = val("letterProfile", "[votre diplôme ou expérience]");
        var fcontact = val("letterContact", "[Téléphone • Email]");
        var fhead = fname + "\n" + fcontact + "\n\n" + fcity + ", le " + todayFr() + "\n\nÀ l'attention de la Direction de " + forg + "\n\n";
        if (type === "motivation") {
          text = fhead +
            "Objet : Candidature au poste de " + fpos + "\n\n" +
            "Madame, Monsieur,\n\n" +
            "Je me permets de vous adresser ma candidature pour le poste de " + fpos + " au sein de votre établissement, dont le sérieux et l'organisation sont reconnus. Ce poste représente pour moi une réelle opportunité de mettre mes compétences à votre service tout en continuant à progresser.\n\n" +
            "Je suis " + fprofile + ". Mon parcours m'a permis de développer des qualités d'organisation, de travail en équipe et de respect des délais, que je souhaite pleinement investir dans vos missions.\n\n" +
            "Je reste à votre disposition pour un entretien ou tout renseignement complémentaire, et je vous remercie du temps consacré à l'étude de ma candidature.\n\n" +
            "Veuillez agréer, Madame, Monsieur, l'expression de mes salutations distinguées.\n\n" +
            "Signature :\n" + fname;
        } else {
          text = fhead +
            "Objet : Demande de candidature — " + fpos + "\n\n" +
            "Madame, Monsieur,\n\n" +
            "J'ai l'honneur de solliciter l'acceptation de ma candidature pour " + fpos + " annoncé par votre établissement. Je suis " + fprofile + " et je remplis les conditions requises telles qu'elles figurent dans l'avis. Vous trouverez ci-joint l'ensemble des pièces constituant mon dossier de candidature.\n\n" +
            "En cas d'admission, je m'engage à accomplir mes missions avec sérieux et responsabilité, dans le respect des règles en vigueur au sein de l'établissement.\n\n" +
            "Dans l'attente de votre réponse, veuillez agréer, Madame, Monsieur, l'expression de mes salutations distinguées.\n\n" +
            "Signature :\n" + fname;
        }
      }
      var ta = $("letterText");
      ta.value = text;
      ta.dir = lang === "fr" ? "ltr" : "rtl";
      ta.lang = lang;
      $("copyFeedback").textContent = "تم توليد النص — راجعه وعدّله قبل الإرسال.";
    }
    $("genLetterBtn").addEventListener("click", generate);
    $("copyLetterBtn").addEventListener("click", function () {
      var ta = $("letterText");
      var fb = $("copyFeedback");
      if (!ta.value.trim()) { fb.textContent = "ولّد النص أولاً."; return; }
      function done() { fb.textContent = "✅ تم نسخ النص."; }
      function fallback() {
        ta.focus(); ta.select();
        try { document.execCommand("copy"); done(); }
        catch (e) { fb.textContent = "تعذّر النسخ التلقائي — حدّد النص وانسخه يدوياً."; }
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(ta.value).then(done, fallback);
      } else fallback();
    });
    $("printLetterBtn").addEventListener("click", function () {
      var area = $("letterPrintArea");
      area.textContent = $("letterText").value;
      area.dir = $("letterText").dir || "rtl";
      area.lang = $("letterText").lang || "ar";
      printSection("letter");
    });
  })();

  /* ================= 6) ضغط الصور عبر Canvas ================= */
  (function imageTool() {
    var originalFile = null;
    var beforeUrl = null, afterUrl = null;
    function fmtSize(bytes) {
      if (bytes < 1024) return bytes + " بايت";
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " كيلوبايت";
      return (bytes / (1024 * 1024)).toFixed(2) + " ميغابايت";
    }
    $("imgQuality").addEventListener("input", function () {
      $("imgQualityVal").textContent = $("imgQuality").value;
    });
    $("imgFile").addEventListener("change", function () {
      var file = $("imgFile").files && $("imgFile").files[0];
      originalFile = file || null;
      $("compressBtn").disabled = !file;
      $("imgDownload").hidden = true;
      $("imgCompare").hidden = true;
      $("imgResult").replaceChildren();
      if (file) {
        $("imgResult").appendChild(el("p", null,
          "الصورة المختارة: " + file.name + " — الحجم الأصلي: " + fmtSize(file.size) +
          ". اضبط العرض والجودة والصيغة ثم اضغط «ضغط الصورة»."));
      }
    });
    $("compressBtn").addEventListener("click", function () {
      if (!originalFile) return;
      var result = $("imgResult");
      result.replaceChildren(el("p", null, "جارٍ الضغط محلياً…"));
      var maxWidth = parseInt($("imgWidth").value, 10);
      if (!maxWidth || maxWidth < 50) maxWidth = 1200;
      var quality = parseInt($("imgQuality").value, 10) / 100;
      var format = $("imgFormat").value;
      var url = URL.createObjectURL(originalFile);
      var img = new Image();
      img.onload = function () {
        var scale = Math.min(1, maxWidth / img.naturalWidth);
        var w = Math.max(1, Math.round(img.naturalWidth * scale));
        var h = Math.max(1, Math.round(img.naturalHeight * scale));
        var canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        var ctx = canvas.getContext("2d");
        if (format === "image/jpeg") { /* خلفية بيضاء للشفافية */
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(0, 0, w, h);
        }
        ctx.drawImage(img, 0, 0, w, h);
        canvas.toBlob(function (blob) {
          URL.revokeObjectURL(url);
          if (!blob) {
            result.replaceChildren(el("p", "error-msg", "تعذّر ضغط هذه الصورة في متصفحك. جرّب صيغة JPEG."));
            return;
          }
          if (beforeUrl) URL.revokeObjectURL(beforeUrl);
          if (afterUrl) URL.revokeObjectURL(afterUrl);
          beforeUrl = URL.createObjectURL(originalFile);
          afterUrl = URL.createObjectURL(blob);
          $("imgBefore").src = beforeUrl;
          $("imgAfter").src = afterUrl;
          $("imgBeforeInfo").textContent = "قبل: " + img.naturalWidth + "×" + img.naturalHeight +
            " بكسل — " + fmtSize(originalFile.size);
          var actualFormat = blob.type || format;
          $("imgAfterInfo").textContent = "بعد: " + w + "×" + h + " بكسل — " + fmtSize(blob.size) +
            " (" + actualFormat.replace("image/", "").toUpperCase() + ")";
          $("imgCompare").hidden = false;
          var ext = actualFormat === "image/png" ? "png" : actualFormat === "image/webp" ? "webp" : "jpg";
          var base = originalFile.name.replace(/\.[^.]+$/, "") || "image";
          var dl = $("imgDownload");
          dl.href = afterUrl;
          dl.download = base + "-compressee." + ext;
          dl.hidden = false;
          result.replaceChildren();
          var savedPct = originalFile.size ? Math.round((1 - blob.size / originalFile.size) * 100) : 0;
          result.appendChild(el("p", null, savedPct > 0
            ? "✅ تم الضغط: وفّرت " + savedPct + "٪ من الحجم (" + fmtSize(originalFile.size) + " ← " + fmtSize(blob.size) + ")."
            : "تمت المعالجة، لكن الحجم لم ينقص (" + fmtSize(blob.size) + "). جرّب عرضاً أصغر أو جودة أقل أو صيغة JPEG."));
          if (format === "image/webp" && actualFormat !== "image/webp") {
            result.appendChild(el("p", "muted", "ملاحظة: متصفحك لا يدعم إخراج WebP، فتم الحفظ بصيغة " + ext.toUpperCase() + " بدلاً منها."));
          }
          if (format === "image/png") {
            result.appendChild(el("p", "muted", "ملاحظة: صيغة PNG لا تستعمل إعداد الجودة؛ تقليل العرض هو ما يصغّر حجمها."));
          }
        }, format, quality);
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        result.replaceChildren(el("p", "error-msg", "تعذّرت قراءة هذا الملف كصورة. اختر صورة صالحة (JPG/PNG/WebP)."));
      };
      img.src = url;
    });
  })();
})();
