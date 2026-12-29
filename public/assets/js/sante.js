/* Concours Maroc — اختبارات مباراة وزارة الصحة والحماية الاجتماعية
   واجهة تدريب أصلية تعمل محلياً بالكامل انطلاقاً من window.CM_SANTE
   (public/assets/js/sante-questions.js).
   - لا innerHTML لبيانات البنك: كل النصوص تُعرض بـ textContent.
   - التقدّم وآخر نتيجة امتحان يُحفظان في localStorage بمفاتيح cm_sante_*.
   - تبديل عناوين الواجهة عربي/فرنسي؛ الأسئلة تبقى كما هي في البنك. */
(function () {
  "use strict";

  /* ================= البيانات والثوابت ================= */
  var RAW = window.CM_SANTE || {};
  function arr(v) { return Array.isArray(v) ? v : []; }

  var QUESTIONS = arr(RAW.questions).filter(function (q) {
    return q && typeof q.q === "string" && Array.isArray(q.choices) &&
      q.choices.length >= 2 && Number.isInteger(q.answer) &&
      q.answer >= 0 && q.answer < q.choices.length;
  });
  var ORAL = arr(RAW.oral).filter(function (o) { return o && typeof o.q === "string"; });
  var DISS = arr(RAW.dissertations).filter(function (d) { return d && typeof d.title === "string"; });
  var SOURCES = arr(RAW.sources).filter(function (s) { return s && (s.name || s.url); });

  var GRADES = [
    { key: "adm3", ar: "متصرفون من الدرجة الثالثة", shortAr: "متصرفون 3", fr: "Administrateurs 3e grade", shortFr: "Admin. 3",
      descAr: "إجازة — سلم 10: تدبير إداري ومالي وقانوني داخل مصالح الوزارة والمؤسسات الصحية.",
      descFr: "Licence — échelle 10 : gestion administrative, financière et juridique." },
    { key: "adm2", ar: "متصرفون من الدرجة الثانية", shortAr: "متصرفون 2", fr: "Administrateurs 2e grade", shortFr: "Admin. 2",
      descAr: "ماستر — سلم 11: قيادة وتدبير استراتيجي، حكامة وتقييم السياسات الصحية.",
      descFr: "Master — échelle 11 : pilotage stratégique, gouvernance et évaluation." },
    { key: "ing", ar: "مهندسون", shortAr: "مهندسون", fr: "Ingénieurs", shortFr: "Ingénieurs",
      descAr: "هندسة الدولة: بنيات وتجهيزات صحية، أنظمة معلومات، هندسة طبية حيوية ولوجستيك.",
      descFr: "Ingénieur d'État : infrastructures, équipements, systèmes d'information, biomédical." },
    { key: "tech", ar: "تقنيون", shortAr: "تقنيون", fr: "Techniciens", shortFr: "Techniciens",
      descAr: "تقنيون إداريون وتقنيون متخصصون: دعم تقني وإداري داخل المصالح والمؤسسات الصحية.",
      descFr: "Techniciens administratifs et spécialisés : appui technique et administratif." }
  ];
  var AXES = [
    { key: "gouvernance", ar: "حكامة المنظومة الصحية والتدبير", fr: "Gouvernance du système de santé et gestion",
      descAr: "هياكل الحكامة، التدبير الإداري والمالي، الموارد البشرية، الصفقات والمراقبة.",
      descFr: "Structures de gouvernance, gestion administrative et financière, RH, marchés publics." },
    { key: "offre", ar: "عرض العلاجات وتنظيم المؤسسات الصحية", fr: "Offre de soins et organisation des établissements de santé",
      descAr: "مستويات العلاجات، الخريطة الصحية، المستشفيات والمراكز الصحية، مسارات المريض.",
      descFr: "Niveaux de soins, carte sanitaire, hôpitaux et centres de santé, parcours patient." },
    { key: "reforme", ar: "إصلاح المنظومة الصحية والحماية الاجتماعية", fr: "Réforme du système de santé et protection sociale",
      descAr: "تعميم الحماية الاجتماعية، التأمين عن المرض، المجموعات الصحية الترابية والوكالات.",
      descFr: "Généralisation de la protection sociale, AMO, groupements sanitaires territoriaux." },
    { key: "culture", ar: "الثقافة العامة والقانون الإداري", fr: "Culture générale et droit administratif",
      descAr: "الدستور، الوظيفة العمومية، القانون الإداري، أخلاقيات المرفق العام وثقافة عامة.",
      descFr: "Constitution, fonction publique, droit administratif, éthique du service public." }
  ];
  var LETTERS = ["أ", "ب", "ج", "د", "هـ", "و"];
  var PAGE = 20;

  /* ================= الترجمة (عناوين الواجهة فقط) ================= */
  var I18N = {
    ar: {
      skip: "تخطَّ إلى المحتوى", brandSub: "مباريات التوظيف بالمغرب",
      navHome: "الرئيسية", navJobs: "المباريات", navGuide: "دليل الصحة",
      navAcademy: "الأكاديمية", navTools: "الأدوات", navSante: "اختبارات الصحة",
      heroTitle: "🏥 اختبارات مباراة وزارة الصحة والحماية الاجتماعية",
      heroText: "تدرّب على أسئلة اختيار من متعدد مصنّفة حسب الدرجة والمحور، مع تصحيح فوري وشرح ومصدر لكل سؤال، ووضع امتحان بمؤقّت، وأسئلة شفوية ومواضيع تحريرية مقترحة بتصاميم للمراجعة.",
      warnStrong: "تنبيه صادق:",
      warnText: "هذه أسئلة ومواضيع تدريبية أصلية أُعدّت للتمرّن فقط، وليست أسئلة رسمية ولا تمثّل أيّ مباراة لوزارة الصحة والحماية الاجتماعية. شروط كل مباراة وطبيعة اختباراتها تُؤخذ دائماً من إعلانها الرسمي.",
      navAxes: "محاور المراجعة", navQcm: "أسئلة QCM", navExam: "وضع الامتحان",
      navOral: "الأسئلة الشفوية", navDiss: "المواضيع التحريرية", navSources: "المصادر",
      axesTitle: "🧭 محاور المراجعة والدرجات",
      axesHint: "انقر أيّ محور أو درجة لفلترة أسئلة QCM والانتقال إليها مباشرة.",
      axesSub: "المحاور الأربعة", gradesSub: "الدرجات المستهدفة",
      qcmTitle: "✏️ أسئلة QCM — وضع التدريب",
      qcmHint: "انقر اختياراً للتصحيح الفوري مع الشرح، أو اكشف الإجابة بزر «إظهار الإجابة». تقدّمك يُحفظ على جهازك فقط.",
      filterGrade: "الدرجة", filterAxis: "المحور", all: "الكل",
      searchLabel: "بحث في الأسئلة والشروح", searchPh: "مثال: الحماية الاجتماعية، gouvernance، AMO…",
      resetFilters: "إعادة تعيين الفلاتر", resetProgress: "تصفير تقدّم التدريب",
      showAllAnswers: "إظهار كل الإجابات", hideAllAnswers: "إخفاء كل الإجابات",
      examTitle: "⏱️ وضع الامتحان",
      examHint: "محاكاة بمؤقّت: دقيقة واحدة لكل سؤال، دون تصحيح حتى الإنهاء. عند انتهاء الوقت يُسلَّم الامتحان تلقائياً.",
      examCountLabel: "عدد الأسئلة", examStart: "ابدأ الامتحان",
      examResultTitle: "🏁 نتيجة الامتحان", examReviewTitle: "مراجعة الأخطاء",
      oralTitle: "🎤 أسئلة شفوية مقترحة للتدريب",
      oralHint: "أسئلة محتملة الصياغة للتمرّن على العرض الشفوي، مع عناصر إجابة مقترحة — ليست أسئلة لجان رسمية.",
      oralSearchLabel: "بحث في الأسئلة الشفوية", oralSearchPh: "مثال: الحكامة، التعريف بالنفس…",
      dissTitle: "📝 مواضيع تحريرية مقترحة للتدريب",
      dissHint: "مواضيع أصلية للتمرّن على التحرير، مع تصميم مقترح (مقدمة / محاور / خاتمة) قابل للطي — ليست مواضيع مباريات سابقة رسمية.",
      sourcesTitle: "🔗 المصادر وتاريخ التحقق",
      sourcesHint: "بُنيت الشروح على هذه المراجع العامة؛ تحقق دائماً من النصوص والإعلانات الرسمية قبل أي ترشيح.",
      sourcesNote: "الأسئلة والمواضيع هنا تدريبية أصلية غير رسمية، ولا تضمن أي نتيجة في مباراة حقيقية.",
      linkGuide: "دليل مباريات الصحة", linkAcademy: "الأكاديمية العامة",
      linkCalendar: "الرزنامة السنوية التقريبية", linkArchive: "أرشيف المباريات السابقة",
      footerText: "Concours Maroc — موقع مستقل غير تابع لوزارة الصحة والحماية الاجتماعية ولا لأي جهة حكومية. الأسئلة تدريبية أصلية ولا تمثّل مباراة رسمية.",
      statQcm: "سؤال QCM", statOral: "سؤال شفوي", statDiss: "موضوع تحريري",
      progressText: "تقدّم التدريب: أجبت عن {a} من {t} سؤالاً ({c} إجابة صحيحة).",
      progressNone: "لم تبدأ التدريب بعد — انقر أيّ اختيار في أسئلة QCM للبدء.",
      confirmResetProgress: "تصفير تقدّم التدريب المحفوظ على هذا الجهاز؟",
      qcmCount: "عرض {s} من {t} سؤالاً مطابقاً للفلاتر.",
      qcmEmpty: "لا سؤال يطابق هذه الفلاتر والبحث. جرّب توسيع الفلاتر أو تغيير كلمة البحث.",
      more: "عرض المزيد من الأسئلة",
      showAnswer: "إظهار الإجابة", hideAnswer: "إخفاء الإجابة", retryQ: "إعادة المحاولة",
      correct: "✅ إجابة صحيحة.", wrong: "❌ إجابة غير صحيحة.",
      rightAnswer: "الإجابة الصحيحة: ", explainLabel: "الشرح: ", sourceLabel: "المصدر: ",
      questionWord: "سؤال",
      examPool: "المتاح بهذه الإعدادات: {p} سؤالاً — سيضم الامتحان {n} سؤالاً في {m} دقيقة.",
      examPoolEmpty: "لا أسئلة متاحة بهذه الإعدادات. غيّر الدرجة أو المحور.",
      examProgress: "السؤال {i} من {n} — أجبت عن {a}",
      examPrev: "السابق", examNext: "الموالي", examFinish: "إنهاء وتسليم", examQuit: "إلغاء الامتحان",
      confirmFinish: "لديك {u} سؤالاً دون إجابة. إنهاء الامتحان وتسليمه الآن؟",
      confirmQuit: "إلغاء الامتحان الجاري دون حفظ نتيجة؟",
      timeUp: "انتهى الوقت — سُلّم الامتحان تلقائياً.",
      examScore: "نتيجتك: {s} من {n} ({p}٪) في {time}.",
      examNoErrors: "🎉 لا أخطاء — أجبت عن كل الأسئلة بشكل صحيح.",
      yourAnswer: "إجابتك: ", noAnswer: "لم تُجب عن هذا السؤال.",
      examRetry: "امتحان جديد بنفس الإعدادات", examBack: "تغيير الإعدادات",
      lastExam: "آخر امتحان محفوظ على هذا الجهاز: {s}/{n} ({p}٪) — {date}.",
      oralShow: "إظهار عناصر الإجابة", oralHide: "إخفاء عناصر الإجابة",
      oralShowAll: "إظهار كل عناصر الإجابة", oralHideAll: "إخفاء كل عناصر الإجابة",
      oralCount: "{t} سؤالاً شفوياً.", oralEmpty: "لا سؤال شفوي يطابق هذا البحث.",
      pointsLabel: "عناصر إجابة مقترحة:",
      dissShow: "عرض التصميم المقترح", dissHide: "إخفاء التصميم المقترح",
      dissCount: "{t} موضوعاً تحريرياً.", dissEmpty: "لا مواضيع لهذه الدرجة حالياً.",
      planIntro: "المقدمة", planAxes: "المحاور", planConclusion: "الخاتمة",
      checkedOn: "تاريخ التحقق: ",
      sourcesEmpty: "لم تُرفق مصادر بعد في بنك الأسئلة.",
      reasoningLabel: "الاستدلال/المرجع: ",
      refsLabel: "مراجع مقترحة:",
      examSystemTitle: "📋 نظام المباراة المعتمد",
      examSystemHint: "بنية الاختبارات كما وردت في المراجع المعتمدة لهذا القسم؛ يبقى إعلان كل مباراة هو المرجع النهائي لشروطها ومددها ومعاملاتها.",
      navExamSystem: "نظام المباراة",
      esWritten: "الاختبار الكتابي", esDuration: "المدة", esCoefficient: "المعامل",
      esOral: "الاختبار الشفوي",
      themeDark: "🌙 الوضع الليلي", themeLight: "☀️ الوضع النهاري"
    },
    fr: {
      skip: "Aller au contenu", brandSub: "Concours de recrutement au Maroc",
      navHome: "Accueil", navJobs: "Concours", navGuide: "Guide Santé",
      navAcademy: "Académie", navTools: "Outils", navSante: "Tests Santé",
      heroTitle: "🏥 Tests du concours du ministère de la Santé et de la Protection sociale",
      heroText: "Entraînez-vous avec des QCM classés par grade et par axe, correction immédiate avec explication et source, mode examen chronométré, questions orales et sujets de dissertation avec plans proposés. Les questions restent en arabe.",
      warnStrong: "Avertissement honnête :",
      warnText: "Ces questions et sujets sont des entraînements originaux, non officiels ; ils ne représentent aucun concours du ministère. Les conditions et épreuves de chaque concours se lisent toujours dans son avis officiel.",
      navAxes: "Axes de révision", navQcm: "QCM", navExam: "Mode examen",
      navOral: "Questions orales", navDiss: "Dissertations", navSources: "Sources",
      axesTitle: "🧭 Axes de révision et grades",
      axesHint: "Cliquez un axe ou un grade pour filtrer les QCM et y accéder directement.",
      axesSub: "Les quatre axes", gradesSub: "Grades visés",
      qcmTitle: "✏️ QCM — mode entraînement",
      qcmHint: "Cliquez un choix pour une correction immédiate avec explication, ou révélez la réponse. Votre progression est conservée sur votre appareil uniquement.",
      filterGrade: "Grade", filterAxis: "Axe", all: "Tous",
      searchLabel: "Rechercher dans les questions et explications", searchPh: "Ex. : protection sociale, gouvernance, AMO…",
      resetFilters: "Réinitialiser les filtres", resetProgress: "Effacer la progression",
      showAllAnswers: "Afficher toutes les réponses", hideAllAnswers: "Masquer toutes les réponses",
      examTitle: "⏱️ Mode examen",
      examHint: "Simulation chronométrée : une minute par question, sans correction avant la fin. À l'expiration du temps, l'examen est remis automatiquement.",
      examCountLabel: "Nombre de questions", examStart: "Commencer l'examen",
      examResultTitle: "🏁 Résultat de l'examen", examReviewTitle: "Revue des erreurs",
      oralTitle: "🎤 Questions orales proposées",
      oralHint: "Questions d'entraînement à l'oral avec éléments de réponse proposés — ce ne sont pas des questions officielles de jury.",
      oralSearchLabel: "Rechercher dans les questions orales", oralSearchPh: "Ex. : gouvernance, présentation…",
      dissTitle: "📝 Sujets de dissertation proposés",
      dissHint: "Sujets originaux d'entraînement à la rédaction, avec plan proposé (introduction / axes / conclusion) — ce ne sont pas des sujets officiels antérieurs.",
      sourcesTitle: "🔗 Sources et date de vérification",
      sourcesHint: "Les explications s'appuient sur ces références générales ; vérifiez toujours les textes et avis officiels avant toute candidature.",
      sourcesNote: "Questions et sujets d'entraînement originaux et non officiels, sans garantie de résultat à un concours réel.",
      linkGuide: "Guide des concours Santé", linkAcademy: "Académie générale",
      linkCalendar: "Calendrier annuel approximatif", linkArchive: "Archive des concours passés",
      footerText: "Concours Maroc — site indépendant, non affilié au ministère de la Santé et de la Protection sociale ni à aucun organisme public. Questions d'entraînement originales.",
      statQcm: "questions QCM", statOral: "questions orales", statDiss: "dissertations",
      progressText: "Progression : {a} questions répondues sur {t} ({c} correctes).",
      progressNone: "Entraînement non commencé — cliquez un choix dans les QCM pour débuter.",
      confirmResetProgress: "Effacer la progression d'entraînement conservée sur cet appareil ?",
      qcmCount: "Affichage de {s} questions sur {t} correspondant aux filtres.",
      qcmEmpty: "Aucune question ne correspond à ces filtres et à cette recherche.",
      more: "Afficher plus de questions",
      showAnswer: "Afficher la réponse", hideAnswer: "Masquer la réponse", retryQ: "Réessayer",
      correct: "✅ Bonne réponse.", wrong: "❌ Mauvaise réponse.",
      rightAnswer: "Bonne réponse : ", explainLabel: "Explication : ", sourceLabel: "Source : ",
      questionWord: "Question",
      examPool: "Disponible avec ces réglages : {p} questions — l'examen comptera {n} questions en {m} min.",
      examPoolEmpty: "Aucune question disponible avec ces réglages. Changez de grade ou d'axe.",
      examProgress: "Question {i} sur {n} — {a} répondues",
      examPrev: "Précédent", examNext: "Suivant", examFinish: "Terminer et remettre", examQuit: "Annuler l'examen",
      confirmFinish: "Il reste {u} questions sans réponse. Terminer et remettre maintenant ?",
      confirmQuit: "Annuler l'examen en cours sans enregistrer de résultat ?",
      timeUp: "Temps écoulé — examen remis automatiquement.",
      examScore: "Votre résultat : {s} sur {n} ({p} %) en {time}.",
      examNoErrors: "🎉 Aucune erreur — toutes les réponses sont correctes.",
      yourAnswer: "Votre réponse : ", noAnswer: "Vous n'avez pas répondu à cette question.",
      examRetry: "Nouvel examen, mêmes réglages", examBack: "Changer les réglages",
      lastExam: "Dernier examen conservé sur cet appareil : {s}/{n} ({p} %) — {date}.",
      oralShow: "Afficher les éléments de réponse", oralHide: "Masquer les éléments de réponse",
      oralShowAll: "Afficher tous les éléments", oralHideAll: "Masquer tous les éléments",
      oralCount: "{t} questions orales.", oralEmpty: "Aucune question orale ne correspond à cette recherche.",
      pointsLabel: "Éléments de réponse proposés :",
      dissShow: "Voir le plan proposé", dissHide: "Masquer le plan proposé",
      dissCount: "{t} sujets de dissertation.", dissEmpty: "Aucun sujet pour ce grade pour le moment.",
      planIntro: "Introduction", planAxes: "Axes", planConclusion: "Conclusion",
      checkedOn: "Vérifié le : ",
      sourcesEmpty: "Aucune source jointe au banc de questions pour le moment.",
      reasoningLabel: "Raisonnement / référence : ",
      refsLabel: "Références proposées :",
      examSystemTitle: "📋 Système du concours adopté",
      examSystemHint: "Structure des épreuves telle qu'elle figure dans les références adoptées pour cette section ; l'avis de chaque concours reste la référence finale.",
      navExamSystem: "Système du concours",
      esWritten: "Épreuve écrite", esDuration: "Durée", esCoefficient: "Coefficient",
      esOral: "Épreuve orale",
      themeDark: "🌙 Mode sombre", themeLight: "☀️ Mode clair"
    }
  };

  /* ================= أدوات عامة ================= */
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function storeGet(key, fallback) {
    try {
      var v = localStorage.getItem(key);
      return v ? JSON.parse(v) : fallback;
    } catch (e) { return fallback; }
  }
  function storeSet(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {}
  }
  function shuffle(a) {
    var r = a.slice();
    for (var i = r.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = r[i]; r[i] = r[j]; r[j] = t;
    }
    return r;
  }
  function fmtTime(sec) {
    sec = Math.max(0, Math.round(sec));
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }
  /* تطبيع بحث عربي/فرنسي: همزات، تاء مربوطة، تشكيل، لكنات لاتينية */
  function norm(s) {
    return String(s == null ? "" : s).toLowerCase()
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[\u064b-\u0652\u0670\u0640]/g, "")
      .replace(/[إأآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه")
      .replace(/ؤ/g, "و").replace(/ئ/g, "ي")
      .replace(/\s+/g, " ").trim();
  }
  function gradeOf(key) { return GRADES.filter(function (g) { return g.key === key; })[0] || null; }
  function axisOf(key) { return AXES.filter(function (a) { return a.key === key; })[0] || null; }
  function gradeLabel(key, short) {
    var g = gradeOf(key);
    if (!g) return key || "";
    return lang === "fr" ? (short ? g.shortFr : g.fr) : (short ? g.shortAr : g.ar);
  }
  function axisLabel(key) {
    var a = axisOf(key);
    if (!a) return key || "";
    return lang === "fr" ? a.fr : a.ar;
  }
  function t(key, vars) {
    var s = (I18N[lang] && I18N[lang][key]) || I18N.ar[key] || key;
    if (vars) Object.keys(vars).forEach(function (k) { s = s.split("{" + k + "}").join(String(vars[k])); });
    return s;
  }
  function sourceNode(source, label) {
    var wrap = el("p", "q-source");
    wrap.appendChild(el("strong", null, label || t("sourceLabel")));
    var text = String(source || "");
    if (/^https?:\/\//i.test(text)) {
      var a = el("a", null, text);
      a.href = text; a.target = "_blank"; a.rel = "noopener noreferrer";
      wrap.appendChild(a);
    } else {
      wrap.appendChild(document.createTextNode(text));
    }
    return wrap;
  }

  /* ================= الحالة ================= */
  var lang = "ar";
  try { if (localStorage.getItem("cm_sante_lang") === "fr") lang = "fr"; } catch (e) {}

  var training = storeGet("cm_sante_training", { answers: {}, revealed: [] });
  if (!training || typeof training !== "object") training = { answers: {}, revealed: [] };
  if (!training.answers || typeof training.answers !== "object") training.answers = {};
  if (!Array.isArray(training.revealed)) training.revealed = [];

  var state = {
    grade: "all", axis: "all", query: "", showAll: false, shown: PAGE,
    oralQuery: "", oralOpen: {}, oralAll: false,
    dissGrade: "all", dissOpen: {}
  };

  function saveTraining() { storeSet("cm_sante_training", training); }
  function isRevealed(id) { return training.revealed.indexOf(id) !== -1; }

  /* ================= الوضع الليلي + اللغة ================= */
  var themeBtn = $("themeToggle");
  function currentTheme() {
    var saved = null;
    try { saved = localStorage.getItem("cm_theme"); } catch (e) {}
    if (saved === "dark" || saved === "light") return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function paintThemeBtn() {
    themeBtn.textContent = currentTheme() === "dark" ? t("themeLight") : t("themeDark");
  }
  themeBtn.addEventListener("click", function () {
    var next = currentTheme() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("cm_theme", next); } catch (e) {}
    paintThemeBtn();
  });

  var logo = $("brandLogo");
  if (logo) logo.addEventListener("error", function () { logo.style.display = "none"; });

  function applyLang() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "fr" ? "ltr" : "rtl";
    document.querySelectorAll("[data-i18n]").forEach(function (n) {
      n.textContent = t(n.getAttribute("data-i18n"));
    });
    document.querySelectorAll("[data-i18n-ph]").forEach(function (n) {
      n.setAttribute("placeholder", t(n.getAttribute("data-i18n-ph")));
    });
    $("langToggle").textContent = lang === "fr" ? "العربية" : "Français";
    paintThemeBtn();
  }
  $("langToggle").addEventListener("click", function () {
    lang = lang === "fr" ? "ar" : "fr";
    try { localStorage.setItem("cm_sante_lang", lang); } catch (e) {}
    renderAll();
  });

  /* ================= التقدّم المحلي ================= */
  function renderProgress() {
    var stats = $("heroStats");
    stats.textContent = "";
    [[QUESTIONS.length, t("statQcm")], [ORAL.length, t("statOral")], [DISS.length, t("statDiss")]]
      .forEach(function (pair) {
        stats.appendChild(el("span", "hstat", pair[0] + " " + pair[1]));
      });

    var answered = 0, correct = 0;
    QUESTIONS.forEach(function (q) {
      if (Object.prototype.hasOwnProperty.call(training.answers, q.id)) {
        answered++;
        if (training.answers[q.id] === q.answer) correct++;
      }
    });
    var pct = QUESTIONS.length ? Math.round(answered / QUESTIONS.length * 100) : 0;
    $("trainProgressFill").style.width = pct + "%";
    $("trainProgressBar").setAttribute("aria-valuenow", String(pct));
    $("trainProgressText").textContent = answered
      ? t("progressText", { a: answered, t: QUESTIONS.length, c: correct })
      : t("progressNone");
  }

  /* ================= محاور المراجعة والدرجات ================= */
  function countWhere(fn) { return QUESTIONS.filter(fn).length; }
  function jumpToQcm() {
    $("qcm").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  function renderAxes() {
    var axisBox = $("axisCards"); axisBox.textContent = "";
    AXES.forEach(function (a) {
      var card = el("button", "axis-card");
      card.type = "button";
      card.appendChild(el("h4", null, axisLabel(a.key)));
      card.appendChild(el("p", null, lang === "fr" ? a.descFr : a.descAr));
      card.appendChild(el("span", "count-badge",
        countWhere(function (q) { return q.axis === a.key; }) + " QCM"));
      card.addEventListener("click", function () {
        state.axis = a.key; state.grade = "all"; state.query = ""; state.shown = PAGE;
        $("qcmSearch").value = "";
        renderQcm(); jumpToQcm();
      });
      axisBox.appendChild(card);
    });

    var gradeBox = $("gradeCards"); gradeBox.textContent = "";
    GRADES.forEach(function (g) {
      var card = el("button", "axis-card");
      card.type = "button";
      card.appendChild(el("h4", null, gradeLabel(g.key)));
      card.appendChild(el("p", null, lang === "fr" ? g.descFr : g.descAr));
      card.appendChild(el("span", "count-badge",
        countWhere(function (q) { return q.grade === g.key; }) + " QCM"));
      card.addEventListener("click", function () {
        state.grade = g.key; state.axis = "all"; state.query = ""; state.shown = PAGE;
        $("qcmSearch").value = "";
        renderQcm(); jumpToQcm();
      });
      gradeBox.appendChild(card);
    });
  }

  /* ================= QCM: فلترة وبحث ================= */
  function questionHaystack(q) {
    return norm([q.id, q.q, q.explain, q.source,
      gradeLabel(q.grade), gradeLabel(q.grade, true),
      axisLabel(q.axis), q.grade, q.axis,
      arr(q.choices).join(" ")].join(" "));
  }
  function matchesSearch(q) {
    if (!state.query) return true;
    var hay = questionHaystack(q);
    return norm(state.query).split(" ").every(function (w) {
      return !w || hay.indexOf(w) !== -1;
    });
  }
  function filteredQcm() {
    return QUESTIONS.filter(function (q) {
      return (state.grade === "all" || q.grade === state.grade) &&
        (state.axis === "all" || q.axis === state.axis) && matchesSearch(q);
    });
  }
  /* عدّادات واجهة: كل عدّاد يحترم بُعد الفلترة الآخر + البحث */
  function buildChips(box, items, active, onPick) {
    box.textContent = "";
    items.forEach(function (item) {
      var b = el("button");
      b.type = "button";
      b.setAttribute("aria-pressed", item.key === active ? "true" : "false");
      b.appendChild(document.createTextNode(item.label + " "));
      b.appendChild(el("span", "cnt", "(" + item.count + ")"));
      b.addEventListener("click", function () { onPick(item.key); });
      box.appendChild(b);
    });
  }
  function renderFilterChips() {
    var gradeItems = [{ key: "all", label: t("all"),
      count: countWhere(function (q) {
        return (state.axis === "all" || q.axis === state.axis) && matchesSearch(q);
      }) }];
    GRADES.forEach(function (g) {
      gradeItems.push({ key: g.key, label: gradeLabel(g.key, true),
        count: countWhere(function (q) {
          return q.grade === g.key &&
            (state.axis === "all" || q.axis === state.axis) && matchesSearch(q);
        }) });
    });
    buildChips($("gradeFilters"), gradeItems, state.grade, function (key) {
      state.grade = key; state.shown = PAGE; renderQcm();
    });

    var axisItems = [{ key: "all", label: t("all"),
      count: countWhere(function (q) {
        return (state.grade === "all" || q.grade === state.grade) && matchesSearch(q);
      }) }];
    AXES.forEach(function (a) {
      axisItems.push({ key: a.key, label: axisLabel(a.key),
        count: countWhere(function (q) {
          return q.axis === a.key &&
            (state.grade === "all" || q.grade === state.grade) && matchesSearch(q);
        }) });
    });
    buildChips($("axisFilters"), axisItems, state.axis, function (key) {
      state.axis = key; state.shown = PAGE; renderQcm();
    });
  }

  function feedbackNode(q, chosen) {
    var box = el("div", "feedback " + (chosen === q.answer ? "ok" : "bad"));
    box.setAttribute("aria-live", "polite");
    if (chosen != null) {
      box.appendChild(el("p", null, chosen === q.answer ? t("correct") : t("wrong")));
    }
    var right = el("p");
    var strong = el("strong", null, t("rightAnswer"));
    right.appendChild(strong);
    right.appendChild(document.createTextNode(
      LETTERS[q.answer] + " — " + q.choices[q.answer]));
    right.setAttribute("dir", "auto");
    box.appendChild(right);
    if (q.explain) {
      var ex = el("p");
      ex.appendChild(el("strong", null, t("explainLabel")));
      ex.appendChild(document.createTextNode(String(q.explain)));
      ex.setAttribute("dir", "auto");
      box.appendChild(ex);
    }
    if (q.reasoning) {
      var rs = el("p");
      rs.appendChild(el("strong", null, t("reasoningLabel")));
      rs.appendChild(document.createTextNode(String(q.reasoning)));
      rs.setAttribute("dir", "auto");
      box.appendChild(rs);
      if (q.source) box.appendChild(sourceNode(q.source));
    } else if (q.source) {
      /* بلا استدلال: يُعرض المصدر تحت عنوان «الاستدلال/المرجع» */
      box.appendChild(sourceNode(q.source, t("reasoningLabel")));
    }
    return box;
  }

  function qcmCard(q, num) {
    var card = el("article", "qcard");
    var head = el("div", "qcard-head");
    head.appendChild(el("span", "q-num", t("questionWord") + " " + num));
    if (q.id) head.appendChild(el("span", "q-code", String(q.id)));
    head.appendChild(el("span", "q-tag", gradeLabel(q.grade)));
    head.appendChild(el("span", "q-tag axis", axisLabel(q.axis)));
    card.appendChild(head);

    var qText = el("p", "q-text", q.q);
    qText.setAttribute("dir", "auto");
    card.appendChild(qText);

    var hasAnswer = Object.prototype.hasOwnProperty.call(training.answers, q.id);
    var chosen = hasAnswer ? training.answers[q.id] : null;
    var revealed = state.showAll || isRevealed(q.id);
    var locked = hasAnswer || revealed;

    var choicesBox = el("div", "choices");
    choicesBox.setAttribute("role", "group");
    q.choices.forEach(function (choice, i) {
      var b = el("button", "choice");
      b.type = "button";
      b.setAttribute("dir", "auto");
      b.appendChild(el("span", "letter", LETTERS[i] + "."));
      b.appendChild(document.createTextNode(String(choice)));
      if (locked) {
        b.disabled = true;
        if (i === q.answer) b.classList.add("correct");
        else if (hasAnswer && i === chosen) b.classList.add("wrong");
      } else {
        b.addEventListener("click", function () {
          training.answers[q.id] = i;
          saveTraining();
          renderQcm(); renderProgress();
        });
      }
      choicesBox.appendChild(b);
    });
    card.appendChild(choicesBox);

    if (hasAnswer || revealed) card.appendChild(feedbackNode(q, hasAnswer ? chosen : null));

    var row = el("div", "btn-row");
    if (!hasAnswer && !state.showAll) {
      var toggle = el("button", "btn secondary small",
        isRevealed(q.id) ? t("hideAnswer") : t("showAnswer"));
      toggle.type = "button";
      toggle.setAttribute("aria-pressed", isRevealed(q.id) ? "true" : "false");
      toggle.addEventListener("click", function () {
        if (isRevealed(q.id)) {
          training.revealed = training.revealed.filter(function (id) { return id !== q.id; });
        } else {
          training.revealed.push(q.id);
        }
        saveTraining(); renderQcm();
      });
      row.appendChild(toggle);
    }
    if (hasAnswer) {
      var retry = el("button", "btn secondary small", t("retryQ"));
      retry.type = "button";
      retry.addEventListener("click", function () {
        delete training.answers[q.id];
        training.revealed = training.revealed.filter(function (id) { return id !== q.id; });
        saveTraining(); renderQcm(); renderProgress();
      });
      row.appendChild(retry);
    }
    if (row.childNodes.length) card.appendChild(row);
    return card;
  }

  function renderQcm() {
    renderFilterChips();
    var toggleAll = $("toggleAllAnswers");
    toggleAll.textContent = state.showAll ? t("hideAllAnswers") : t("showAllAnswers");
    toggleAll.setAttribute("aria-pressed", state.showAll ? "true" : "false");

    var list = filteredQcm();
    var visible = list.slice(0, state.shown);
    $("qcmCount").textContent = t("qcmCount", { s: visible.length, t: list.length });

    var box = $("qcmList");
    box.textContent = "";
    if (!list.length) {
      box.appendChild(el("p", "empty-msg", t("qcmEmpty")));
    } else {
      visible.forEach(function (q, i) { box.appendChild(qcmCard(q, i + 1)); });
    }
    var more = $("qcmMore");
    more.hidden = list.length <= visible.length;
    more.textContent = t("more") + " (" + (list.length - visible.length) + ")";
  }

  $("qcmSearch").addEventListener("input", function (e) {
    state.query = e.target.value; state.shown = PAGE; renderQcm();
  });
  $("toggleAllAnswers").addEventListener("click", function () {
    state.showAll = !state.showAll; renderQcm();
  });
  $("resetFilters").addEventListener("click", function () {
    state.grade = "all"; state.axis = "all"; state.query = "";
    state.showAll = false; state.shown = PAGE;
    $("qcmSearch").value = "";
    renderQcm();
  });
  $("resetProgress").addEventListener("click", function () {
    if (!window.confirm(t("confirmResetProgress"))) return;
    training = { answers: {}, revealed: [] };
    saveTraining(); renderQcm(); renderProgress();
  });
  $("qcmMore").addEventListener("click", function () {
    state.shown += PAGE; renderQcm();
  });

  /* ================= وضع الامتحان ================= */
  var exam = null; /* {items, answers, index, deadline, timerId, settings, startedAt} */

  function fillExamSelects() {
    var gSel = $("examGrade"), aSel = $("examAxis");
    var gVal = gSel.value || "all", aVal = aSel.value || "all";
    gSel.textContent = ""; aSel.textContent = "";
    var go = el("option", null, t("all")); go.value = "all"; gSel.appendChild(go);
    GRADES.forEach(function (g) {
      var o = el("option", null, gradeLabel(g.key) + " (" +
        countWhere(function (q) { return q.grade === g.key; }) + ")");
      o.value = g.key; gSel.appendChild(o);
    });
    var ao = el("option", null, t("all")); ao.value = "all"; aSel.appendChild(ao);
    AXES.forEach(function (a) {
      var o = el("option", null, axisLabel(a.key) + " (" +
        countWhere(function (q) { return q.axis === a.key; }) + ")");
      o.value = a.key; aSel.appendChild(o);
    });
    gSel.value = gVal; aSel.value = aVal;
    if (!gSel.value) gSel.value = "all";
    if (!aSel.value) aSel.value = "all";
  }
  function examPool() {
    var g = $("examGrade").value, a = $("examAxis").value;
    return QUESTIONS.filter(function (q) {
      return (g === "all" || q.grade === g) && (a === "all" || q.axis === a);
    });
  }
  function renderExamSetup() {
    fillExamSelects();
    var pool = examPool();
    var wanted = parseInt($("examCount").value, 10) || 10;
    var n = Math.min(wanted, pool.length);
    $("examPoolInfo").textContent = pool.length
      ? t("examPool", { p: pool.length, n: n, m: n })
      : t("examPoolEmpty");
    var start = $("examStart");
    start.textContent = t("examStart");
    start.disabled = pool.length === 0;

    var last = storeGet("cm_sante_exam_last", null);
    var lastBox = $("examLast");
    lastBox.textContent = "";
    if (last && last.total) {
      lastBox.appendChild(el("span", null, t("lastExam", {
        s: last.score, n: last.total, p: last.pct, date: last.date || ""
      })));
    }
  }
  ["examGrade", "examAxis", "examCount"].forEach(function (id) {
    $(id).addEventListener("change", renderExamSetup);
  });

  function startExam() {
    var pool = examPool();
    if (!pool.length) return;
    var wanted = parseInt($("examCount").value, 10) || 10;
    var items = shuffle(pool).slice(0, Math.min(wanted, pool.length));
    exam = {
      items: items,
      answers: items.map(function () { return null; }),
      index: 0,
      startedAt: Date.now(),
      deadline: Date.now() + items.length * 60 * 1000,
      timerId: null,
      settings: { grade: $("examGrade").value, axis: $("examAxis").value, count: wanted }
    };
    $("examSetup").hidden = true;
    $("examResult").hidden = true;
    $("examRun").hidden = false;
    exam.timerId = setInterval(tickExam, 250);
    tickExam();
    renderExamQuestion();
    $("exam").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  function tickExam() {
    if (!exam) return;
    var left = Math.max(0, Math.round((exam.deadline - Date.now()) / 1000));
    var timer = $("examTimer");
    timer.textContent = "⏱️ " + fmtTime(left);
    timer.classList.toggle("low", left <= 60);
    if (left <= 0) finishExam(true);
  }
  function renderExamQuestion() {
    if (!exam) return;
    var q = exam.items[exam.index];
    var answered = exam.answers.filter(function (a) { return a != null; }).length;
    $("examProgressText").textContent = t("examProgress", {
      i: exam.index + 1, n: exam.items.length, a: answered
    });
    var pct = Math.round(answered / exam.items.length * 100);
    $("examProgressFill").style.width = pct + "%";
    $("examProgressBar").setAttribute("aria-valuenow", String(pct));

    var dots = $("examDots");
    dots.textContent = "";
    exam.items.forEach(function (_, i) {
      var d = el("button", null, String(i + 1));
      d.type = "button";
      if (exam.answers[i] != null) d.classList.add("answered");
      if (i === exam.index) d.classList.add("current");
      d.setAttribute("aria-label", t("questionWord") + " " + (i + 1));
      d.addEventListener("click", function () { exam.index = i; renderExamQuestion(); });
      dots.appendChild(d);
    });

    var box = $("examQuestion");
    box.textContent = "";
    var head = el("div", "qcard-head");
    head.appendChild(el("span", "q-num", t("questionWord") + " " + (exam.index + 1)));
    if (q.id) head.appendChild(el("span", "q-code", String(q.id)));
    head.appendChild(el("span", "q-tag", gradeLabel(q.grade)));
    head.appendChild(el("span", "q-tag axis", axisLabel(q.axis)));
    box.appendChild(head);
    var qText = el("p", "q-text", q.q);
    qText.setAttribute("dir", "auto");
    box.appendChild(qText);

    var choicesBox = el("div", "choices");
    choicesBox.setAttribute("role", "group");
    q.choices.forEach(function (choice, i) {
      var b = el("button", "choice" + (exam.answers[exam.index] === i ? " selected" : ""));
      b.type = "button";
      b.setAttribute("dir", "auto");
      b.setAttribute("aria-pressed", exam.answers[exam.index] === i ? "true" : "false");
      b.appendChild(el("span", "letter", LETTERS[i] + "."));
      b.appendChild(document.createTextNode(String(choice)));
      b.addEventListener("click", function () {
        exam.answers[exam.index] = i;
        renderExamQuestion();
      });
      choicesBox.appendChild(b);
    });
    box.appendChild(choicesBox);

    $("examPrev").textContent = t("examPrev");
    $("examNext").textContent = t("examNext");
    $("examFinish").textContent = t("examFinish");
    $("examQuit").textContent = t("examQuit");
    $("examPrev").disabled = exam.index === 0;
    $("examNext").disabled = exam.index === exam.items.length - 1;
  }
  $("examStart").addEventListener("click", startExam);
  $("examPrev").addEventListener("click", function () {
    if (exam && exam.index > 0) { exam.index--; renderExamQuestion(); }
  });
  $("examNext").addEventListener("click", function () {
    if (exam && exam.index < exam.items.length - 1) { exam.index++; renderExamQuestion(); }
  });
  $("examFinish").addEventListener("click", function () {
    if (!exam) return;
    var unanswered = exam.answers.filter(function (a) { return a == null; }).length;
    if (unanswered && !window.confirm(t("confirmFinish", { u: unanswered }))) return;
    finishExam(false);
  });
  $("examQuit").addEventListener("click", function () {
    if (!exam) return;
    if (!window.confirm(t("confirmQuit"))) return;
    clearInterval(exam.timerId);
    exam = null;
    $("examRun").hidden = true;
    $("examSetup").hidden = false;
    renderExamSetup();
  });

  function finishExam(timeUp) {
    if (!exam) return;
    clearInterval(exam.timerId);
    var items = exam.items, answers = exam.answers;
    var score = 0;
    items.forEach(function (q, i) { if (answers[i] === q.answer) score++; });
    var pct = items.length ? Math.round(score / items.length * 100) : 0;
    var usedSec = Math.round((Date.now() - exam.startedAt) / 1000);
    var settings = exam.settings;
    exam = null;

    storeSet("cm_sante_exam_last", {
      score: score, total: items.length, pct: pct,
      grade: settings.grade, axis: settings.axis, count: settings.count,
      secondsUsed: usedSec,
      date: new Date().toISOString().slice(0, 10)
    });

    $("examRun").hidden = true;
    $("examResult").hidden = false;
    var summary = $("examSummary");
    summary.textContent = "";
    if (timeUp) summary.appendChild(el("p", "muted", t("timeUp")));
    var line = el("p");
    line.appendChild(el("span", "big-num", score + "/" + items.length));
    line.appendChild(document.createTextNode(" — " +
      t("examScore", { s: score, n: items.length, p: pct, time: fmtTime(usedSec) })));
    summary.appendChild(line);

    var review = $("examReview");
    review.textContent = "";
    var errors = items.map(function (q, i) { return { q: q, chosen: answers[i], i: i }; })
      .filter(function (r) { return r.chosen !== r.q.answer; });
    if (!errors.length) {
      review.appendChild(el("p", null, t("examNoErrors")));
    } else {
      errors.forEach(function (r) {
        var item = el("article", "review-item");
        var head = el("div", "qcard-head");
        head.appendChild(el("span", "q-num", t("questionWord") + " " + (r.i + 1)));
        if (r.q.id) head.appendChild(el("span", "q-code", String(r.q.id)));
        head.appendChild(el("span", "q-tag", gradeLabel(r.q.grade)));
        head.appendChild(el("span", "q-tag axis", axisLabel(r.q.axis)));
        item.appendChild(head);
        var qt = el("p", "q-text", r.q.q);
        qt.setAttribute("dir", "auto");
        item.appendChild(qt);
        var yours = el("p", "your", r.chosen == null
          ? t("noAnswer")
          : t("yourAnswer") + LETTERS[r.chosen] + " — " + r.q.choices[r.chosen]);
        yours.setAttribute("dir", "auto");
        item.appendChild(yours);
        item.appendChild(feedbackNode(r.q, null));
        review.appendChild(item);
      });
    }
    $("examRetry").textContent = t("examRetry");
    $("examBack").textContent = t("examBack");
    $("examResult").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  $("examRetry").addEventListener("click", function () {
    var last = storeGet("cm_sante_exam_last", null);
    if (last) {
      $("examGrade").value = last.grade || "all";
      $("examAxis").value = last.axis || "all";
      $("examCount").value = String(last.count || 10);
    }
    startExam();
  });
  $("examBack").addEventListener("click", function () {
    $("examResult").hidden = true;
    $("examSetup").hidden = false;
    renderExamSetup();
  });

  /* ================= الأسئلة الشفوية ================= */
  function filteredOral() {
    if (!state.oralQuery) return ORAL;
    var words = norm(state.oralQuery).split(" ");
    return ORAL.filter(function (o) {
      var hay = norm([o.id, o.theme, o.q, arr(o.points).join(" ")].join(" "));
      return words.every(function (w) { return !w || hay.indexOf(w) !== -1; });
    });
  }
  function renderOral() {
    var list = filteredOral();
    $("oralCount").textContent = t("oralCount", { t: list.length });
    var toggleAll = $("oralToggleAll");
    toggleAll.textContent = state.oralAll ? t("oralHideAll") : t("oralShowAll");
    toggleAll.setAttribute("aria-pressed", state.oralAll ? "true" : "false");

    var box = $("oralList");
    box.textContent = "";
    if (!list.length) {
      box.appendChild(el("p", "empty-msg", t("oralEmpty")));
      return;
    }
    list.forEach(function (o, i) {
      var card = el("article", "qcard");
      var head = el("div", "qcard-head");
      head.appendChild(el("span", "q-num", t("questionWord") + " " + (i + 1)));
      if (o.id) head.appendChild(el("span", "q-code", String(o.id)));
      if (o.theme) head.appendChild(el("span", "q-tag axis", String(o.theme)));
      card.appendChild(head);
      var qt = el("p", "q-text", o.q);
      qt.setAttribute("dir", "auto");
      card.appendChild(qt);

      var open = state.oralAll || !!state.oralOpen[o.id || i];
      if (open && (arr(o.points).length || o.reasoning)) {
        var pts = el("div", "oral-points");
        if (arr(o.points).length) {
          pts.appendChild(el("strong", null, t("pointsLabel")));
          var ul = el("ul");
          arr(o.points).forEach(function (p) {
            var li = el("li", null, String(p));
            li.setAttribute("dir", "auto");
            ul.appendChild(li);
          });
          pts.appendChild(ul);
        }
        if (o.reasoning) {
          var rs = el("p");
          rs.appendChild(el("strong", null, t("reasoningLabel")));
          rs.appendChild(document.createTextNode(String(o.reasoning)));
          rs.setAttribute("dir", "auto");
          pts.appendChild(rs);
        }
        card.appendChild(pts);
      }
      var row = el("div", "btn-row");
      var toggle = el("button", "btn secondary small", open ? t("oralHide") : t("oralShow"));
      toggle.type = "button";
      toggle.setAttribute("aria-pressed", open ? "true" : "false");
      toggle.addEventListener("click", function () {
        if (state.oralAll) {
          /* إغلاق فردي أثناء «إظهار الكل»: نثبّت حالة الباقي ثم نغلق هذا */
          list.forEach(function (x, xi) { state.oralOpen[x.id || xi] = true; });
          state.oralAll = false;
          state.oralOpen[o.id || i] = false;
        } else {
          state.oralOpen[o.id || i] = !state.oralOpen[o.id || i];
        }
        renderOral();
      });
      row.appendChild(toggle);
      card.appendChild(row);
      box.appendChild(card);
    });
  }
  $("oralSearch").addEventListener("input", function (e) {
    state.oralQuery = e.target.value; renderOral();
  });
  $("oralToggleAll").addEventListener("click", function () {
    state.oralAll = !state.oralAll;
    if (!state.oralAll) state.oralOpen = {};
    renderOral();
  });

  /* ================= المواضيع التحريرية ================= */
  function renderDiss() {
    var items = [{ key: "all", label: t("all"), count: DISS.length }];
    GRADES.forEach(function (g) {
      items.push({ key: g.key, label: gradeLabel(g.key, true),
        count: DISS.filter(function (d) { return d.grade === g.key; }).length });
    });
    buildChips($("dissGradeFilters"), items, state.dissGrade, function (key) {
      state.dissGrade = key; renderDiss();
    });

    var list = DISS.filter(function (d) {
      return state.dissGrade === "all" || d.grade === state.dissGrade;
    });
    $("dissCount").textContent = t("dissCount", { t: list.length });
    var box = $("dissList");
    box.textContent = "";
    if (!list.length) {
      box.appendChild(el("p", "empty-msg", t("dissEmpty")));
      return;
    }
    list.forEach(function (d, i) {
      var card = el("article", "qcard");
      var head = el("div", "qcard-head");
      head.appendChild(el("span", "q-num", (lang === "fr" ? "Sujet " : "موضوع ") + (i + 1)));
      if (d.id) head.appendChild(el("span", "q-code", String(d.id)));
      head.appendChild(el("span", "q-tag", gradeLabel(d.grade)));
      if (d.theme) head.appendChild(el("span", "q-tag axis", String(d.theme)));
      card.appendChild(head);
      var title = el("p", "q-text", d.title);
      title.setAttribute("dir", "auto");
      card.appendChild(title);

      var open = !!state.dissOpen[d.id || i];
      if (open && (d.plan || arr(d.refs).length)) {
        var plan = el("div", "plan-box");
        if (!d.plan) d = Object.assign({}, d, { plan: {} });
        if (d.plan.intro) {
          plan.appendChild(el("h4", null, t("planIntro")));
          var intro = el("p", null, String(d.plan.intro));
          intro.setAttribute("dir", "auto");
          plan.appendChild(intro);
        }
        if (arr(d.plan.axes).length) {
          plan.appendChild(el("h4", null, t("planAxes")));
          var ul = el("ul");
          arr(d.plan.axes).forEach(function (a) {
            var text = (a && typeof a === "object")
              ? [a.title, a.text].filter(Boolean).join(" — ")
              : String(a);
            var li = el("li", null, text);
            li.setAttribute("dir", "auto");
            ul.appendChild(li);
          });
          plan.appendChild(ul);
        }
        if (d.plan.conclusion) {
          plan.appendChild(el("h4", null, t("planConclusion")));
          var concl = el("p", null, String(d.plan.conclusion));
          concl.setAttribute("dir", "auto");
          plan.appendChild(concl);
        }
        if (arr(d.refs).length) {
          plan.appendChild(el("h4", null, t("refsLabel")));
          var rul = el("ul");
          arr(d.refs).forEach(function (r) {
            var li = el("li");
            var text = String(r);
            if (/^https?:\/\//i.test(text)) {
              var a = el("a", null, text);
              a.href = text; a.target = "_blank"; a.rel = "noopener noreferrer";
              li.appendChild(a);
            } else {
              li.textContent = text;
            }
            li.setAttribute("dir", "auto");
            rul.appendChild(li);
          });
          plan.appendChild(rul);
        }
        card.appendChild(plan);
      }
      var row = el("div", "btn-row");
      var toggle = el("button", "btn secondary small", open ? t("dissHide") : t("dissShow"));
      toggle.type = "button";
      toggle.setAttribute("aria-pressed", open ? "true" : "false");
      toggle.addEventListener("click", function () {
        state.dissOpen[d.id || i] = !state.dissOpen[d.id || i];
        renderDiss();
      });
      row.appendChild(toggle);
      card.appendChild(row);
      box.appendChild(card);
    });
  }

  /* ================= المصادر ================= */
  function renderSources() {
    var box = $("sourcesList");
    box.textContent = "";
    if (!SOURCES.length) {
      box.appendChild(el("li", null, t("sourcesEmpty")));
      return;
    }
    SOURCES.forEach(function (s) {
      var li = el("li");
      var url = String(s.url || "");
      if (/^https?:\/\//i.test(url)) {
        var a = el("a", null, String(s.name || url));
        a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer";
        li.appendChild(a);
      } else {
        li.appendChild(el("span", null, String(s.name || url)));
      }
      if (s.checked) {
        li.appendChild(el("span", "checked", t("checkedOn") + String(s.checked)));
      }
      box.appendChild(li);
    });
  }

  /* ================= نظام المباراة المعتمد ================= */
  function renderExamSystem() {
    var es = RAW.examSystem;
    var section = $("examSystem"), nav = $("examSystemNav");
    var fields = [
      ["written", "esWritten"], ["duration", "esDuration"],
      ["coefficient", "esCoefficient"], ["oral", "esOral"]
    ];
    var present = (es && typeof es === "object")
      ? fields.filter(function (f) {
          var v = es[f[0]];
          return v != null && String(v).trim() !== "";
        })
      : [];
    if (!present.length && !(es && es.source)) {
      section.hidden = true;
      if (nav) nav.hidden = true;
      return;
    }
    section.hidden = false;
    if (nav) nav.hidden = false;
    var body = $("examSystemBody");
    body.textContent = "";
    present.forEach(function (f) {
      var cell = el("div", "axis-card");
      cell.appendChild(el("h4", null, t(f[1])));
      var val = el("p", null, String(es[f[0]]));
      val.setAttribute("dir", "auto");
      cell.appendChild(val);
      body.appendChild(cell);
    });
    var srcBox = $("examSystemSource");
    srcBox.textContent = "";
    if (es.source) srcBox.appendChild(sourceNode(es.source));
  }

  /* ================= الإقلاع ================= */
  function renderAll() {
    applyLang();
    renderProgress();
    renderExamSystem();
    renderAxes();
    renderQcm();
    if (exam) renderExamQuestion(); else renderExamSetup();
    renderOral();
    renderDiss();
    renderSources();
  }
  renderAll();
})();
