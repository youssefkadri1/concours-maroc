"use strict";
/* Concours Maroc — واجهة مستقلة. كل البيانات تأتي من /jobs.json فقط. */
const I18N = {
  ar: {
    skip: "تجاوز إلى المحتوى", brandSub: "مباريات التوظيف بالمغرب",
    navJobs: "المباريات", navEligibility: "أداة الأهلية", navAcademy: "الأكاديمية",
    navTools: "الأدوات", navAbout: "حول المنصة", navGuides: "الأدلة", navCalendar: "الرزنامة", navArchive: "الأرشيف", themeAria: "تبديل الوضع الليلي",
    heroBadge: "منصة مستقلة · المصدر الرسمي هو المرجع",
    heroTitle: "لقى المباراة اللي تناسب الشهادة ديالك، قبل ما يسالي الأجل",
    heroSub: "ابحث بالعربية أو الفرنسية، صفِّ حسب المدينة والشهادة والتخصص، واحفظ مفضّلتك. كل إعلان مربوط بمصدره الرسمي للتحقق قبل الترشيح.",
    searchLabel: "البحث عن مباراة", searchPh: "مثال: ماستر القانون، تقني متخصص، Santé…", searchBtn: "ابحث",
    statsTitle: "إحصائيات من البيانات الحالية", statActive: "مباراة نشطة",
    statEnding: "تنتهي خلال 7 أيام", statPositions: "منصب معروف مجموعاً", statOrgs: "مؤسسة توظّف حالياً",
    jobsTitle: "المباريات", fCity: "المدينة", fRegion: "الجهة", fDiploma: "الشهادة",
    fSpecialty: "التخصص", fOrg: "المؤسسة", fSector: "القطاع", fDeadline: "الأجل",
    all: "الكل", dToday: "اليوم", dWeek: "هذا الأسبوع", d7: "ينتهي خلال 7 أيام",
    fMinPos: "حد أدنى للمناصب", fFavs: "المفضلة فقط ♥", fExpired: "إظهار المنتهية/الملغاة",
    reset: "إعادة تعيين", latestTitle: "أحدث المباريات", endingTitle: "تنتهي قريباً",
    todayWeekTitle: "آجال اليوم وهذا الأسبوع", orgsTitle: "مؤسسات توظّف حالياً",
    catsTitle: "تصنيفات للفلترة السريعة", calendarTitle: "الآجال المقبلة",
    favsTitle: "مفضّلتي ♥", favsEmpty: "لا توجد مباريات محفوظة بعد. اضغط قلب أي بطاقة لحفظها هنا على جهازك.",
    eligTitle: "شنو نقدر ندوز بالشهادة ديالي؟",
    eligIntro: "أداة إرشادية تقارن معطياتك فقط بالشروط الموجودة فعلاً في بياناتنا. غياب شرط من البيانات يعني «يحتاج تحققاً» في الإعلان الرسمي، ولا يوجد أي ضمان للقبول.",
    eLevel: "المستوى / الشهادة", eChoose: "اختر…", eOther: "شهادة أخرى",
    eDiploma: "اسم الشهادة (اختياري)", eSpecialty: "التخصص",
    eSpecialtyPh: "مثال: القانون، التمريض، المعلوميات…", eAge: "العمر (اختياري)",
    eCity: "المدينة المفضلة (اختياري)", eExp: "سنوات الخبرة (اختياري)",
    eFields: "مجالات مفضلة", fieldHealth: "الصحة", fieldEdu: "التعليم", fieldLaw: "القانون",
    fieldTech: "تقني / هندسة", fieldAdmin: "الإدارة", fieldSecurity: "الأمن والدفاع",
    eSubmit: "تحقق من المطابقة", noticeTitle: "تنبيه الاستقلال والتحقق",
    noticeText: "Concours Maroc منصة مستقلة وليست جهة رسمية ولا تمثل أي إدارة. المعلومات المعروضة ملخصات من مصادر رسمية قد تتغير؛ المرجع الوحيد للترشيح هو الإعلان الرسمي المنشور لدى الجهة المنظمة. تحقق دائماً من الأجل والشروط والوثائق في المصدر قبل أي إجراء، ولا تدفع أي مبلغ لأي وسيط.",
    privacy: "الخصوصية", terms: "شروط الاستعمال", contact: "تواصل / إبلاغ عن خطأ",
    officialPortal: "بوابة التشغيل العمومي الرسمية",
    footerNote: "منصة مستقلة — ليست موقعاً رسمياً.",
    bnHome: "الرئيسية", bnElig: "الأهلية", bnFavs: "المفضلة",
    swUpdate: "يتوفر تحديث جديد للمنصة.", swReload: "تحديث الآن",
    loading: "جارٍ تحميل البيانات…",
    updatedAt: "آخر تحديث للبيانات: {date}",
    waitingFirst: "بانتظار أول جلب تلقائي للبيانات. في الانتظار، راجع الإعلانات مباشرة في ",
    officialLink: "بوابة التشغيل العمومي الرسمية (emploi-public.ma)",
    fetchError: "تعذّر تحميل البيانات حالياً. تحقق من اتصالك ثم أعد المحاولة، أو راجع ",
    results: "{n} مباراة معروضة", noResults: "لا توجد مباريات مطابقة لبحثك وفلاترك. جرّب توسيع المعايير.",
    noJobsYet: "لا توجد مباريات منشورة في بياناتنا بعد. هذا لا يعني غياب مباريات في المغرب؛ راجع المصدر الرسمي: ",
    positions: "المناصب", deadline: "آخر أجل", examDate: "تاريخ الامتحان", published: "نُشرت",
    city: "المدينة", region: "الجهة", diplomas: "الشهادات", specialties: "التخصصات",
    grade: "الدرجة", age: "السن", ageFrom: "من {n}", ageTo: "إلى {n}", ageUnit: "سنة",
    lastVerified: "آخر تحقق", details: "التفاصيل", officialSource: "الإعلان الرسمي",
    source: "المصدر", statusActive: "نشطة", statusExpired: "منتهية", statusCancelled: "ملغاة",
    endsToday: "ينتهي اليوم!", endsTomorrow: "ينتهي غداً", daysLeft: "بقي {n} يوم",
    favAdd: "حفظ في المفضلة", favRemove: "إزالة من المفضلة",
    noneYet: "لا شيء لعرضه من البيانات الحالية بعد.",
    catDiploma: "حسب الشهادة", catSpecialty: "حسب التخصص", catCity: "حسب المدينة",
    eligNoData: "لا توجد بيانات مباريات بعد لمقارنتها بشهادتك. عد بعد أول جلب تلقائي، أو راجع الإعلانات الرسمية مباشرة.",
    eligMatch: "مطابقة للشروط المتوفرة", eligCheck: "تحتاج تحققاً", eligNo: "شرط غير مستوفى",
    eligDisclaimer: "هذه النتائج إرشادية فقط ومبنية على الشروط المتوفرة في بياناتنا؛ لا ضمان للقبول، والمرجع هو الإعلان الرسمي.",
    rDiplomaOk: "الشهادة مطابقة لما هو معلن: {v}",
    rDiplomaHigher: "شهادتك أعلى من المستوى المعلن ({v})؛ بعض الإعلانات تشترط الشهادة المطلوبة بالضبط — تحقق من الإعلان الرسمي.",
    rDiplomaLower: "المستوى المعلن ({v}) أعلى من شهادتك حسب البيانات المتوفرة.",
    rDiplomaUnknown: "الشهادة المطلوبة غير مذكورة في بياناتنا لهذه المباراة — تحتاج تحققاً في الإعلان الرسمي.",
    rDiplomaUnclear: "تعذّرت مقارنة شهادتك بالمعلن ({v}) تلقائياً — تحتاج تحققاً.",
    rSpecOk: "التخصص مطابق للمعلن: {v}",
    rSpecDiff: "التخصصات المعلنة ({v}) لا تطابق تخصصك المدخل ظاهرياً — قد توجد تخصصات مقاربة مقبولة، تحقق من الإعلان.",
    rSpecUnknown: "التخصصات المطلوبة غير مذكورة في بياناتنا — تحتاج تحققاً.",
    rSpecMissing: "لم تدخل تخصصك، والتخصصات المعلنة هي: {v}",
    rAgeOk: "العمر داخل الحد المعلن ({v}).",
    rAgeOut: "العمر خارج الحد المعلن ({v}).",
    rAgeUnknown: "حد السن غير مذكور في بياناتنا أو لم تدخل عمرك — يحتاج تحققاً.",
    rCityMatch: "المدينة توافق تفضيلك: {v}",
    rCityDiff: "مكان التعيين المعلن ({v}) يختلف عن مدينتك المفضلة (تفضيل فقط، ليس شرطاً).",
    rFieldMatch: "توافق أحد مجالاتك المفضلة.",
    rExpUnknown: "شرط الخبرة غير مذكور في بياناتنا — تحقق منه في الإعلان الرسمي.",
    dataStatus: "حالة الجلب: {v}"
  },
  fr: {
    skip: "Aller au contenu", brandSub: "Concours de recrutement au Maroc",
    navJobs: "Concours", navEligibility: "Éligibilité", navAcademy: "Académie",
    navTools: "Outils", navAbout: "À propos", navGuides: "Guides", navCalendar: "Calendrier", navArchive: "Archive", themeAria: "Basculer le mode sombre",
    heroBadge: "Plateforme indépendante · la source officielle fait foi",
    heroTitle: "Trouvez le concours adapté à votre diplôme, avant la date limite",
    heroSub: "Recherchez en arabe ou en français, filtrez par ville, diplôme et spécialité, et gardez vos favoris. Chaque annonce renvoie à sa source officielle.",
    searchLabel: "Rechercher un concours", searchPh: "Ex. : Master Droit, technicien spécialisé, الصحة…", searchBtn: "Rechercher",
    statsTitle: "Statistiques des données actuelles", statActive: "concours actifs",
    statEnding: "se terminent sous 7 jours", statPositions: "postes connus au total", statOrgs: "organismes qui recrutent",
    jobsTitle: "Concours", fCity: "Ville", fRegion: "Région", fDiploma: "Diplôme",
    fSpecialty: "Spécialité", fOrg: "Organisme", fSector: "Secteur", fDeadline: "Échéance",
    all: "Tous", dToday: "Aujourd'hui", dWeek: "Cette semaine", d7: "Se termine sous 7 jours",
    fMinPos: "Postes minimum", fFavs: "Favoris uniquement ♥", fExpired: "Afficher expirés/annulés",
    reset: "Réinitialiser", latestTitle: "Concours les plus récents", endingTitle: "Se terminent bientôt",
    todayWeekTitle: "Échéances du jour et de la semaine", orgsTitle: "Organismes qui recrutent",
    catsTitle: "Catégories pour filtrer vite", calendarTitle: "Prochaines échéances",
    favsTitle: "Mes favoris ♥", favsEmpty: "Aucun concours enregistré. Touchez le cœur d'une carte pour le garder ici, sur votre appareil.",
    eligTitle: "Quels concours puis-je passer avec mon diplôme ?",
    eligIntro: "Outil indicatif : il compare votre profil uniquement aux conditions présentes dans nos données. Une condition absente des données signifie « à vérifier » dans l'avis officiel. Aucune garantie d'admission.",
    eLevel: "Niveau / diplôme", eChoose: "Choisir…", eOther: "Autre diplôme",
    eDiploma: "Nom du diplôme (optionnel)", eSpecialty: "Spécialité",
    eSpecialtyPh: "Ex. : Droit, soins infirmiers, informatique…", eAge: "Âge (optionnel)",
    eCity: "Ville préférée (optionnel)", eExp: "Années d'expérience (optionnel)",
    eFields: "Domaines préférés", fieldHealth: "Santé", fieldEdu: "Enseignement", fieldLaw: "Droit",
    fieldTech: "Technique / ingénierie", fieldAdmin: "Administration", fieldSecurity: "Sécurité et défense",
    eSubmit: "Vérifier l'éligibilité", noticeTitle: "Indépendance et vérification",
    noticeText: "Concours Maroc est une plateforme indépendante, pas un organisme officiel. Les informations sont des résumés de sources officielles susceptibles d'évoluer ; seul l'avis officiel de l'organisateur fait foi. Vérifiez toujours l'échéance, les conditions et les pièces à la source, et ne payez aucun intermédiaire.",
    privacy: "Confidentialité", terms: "Conditions d'utilisation", contact: "Contact / signaler une erreur",
    officialPortal: "Portail officiel de l'emploi public",
    footerNote: "Plateforme indépendante — pas un site officiel.",
    bnHome: "Accueil", bnElig: "Éligibilité", bnFavs: "Favoris",
    swUpdate: "Une mise à jour est disponible.", swReload: "Mettre à jour",
    loading: "Chargement des données…",
    updatedAt: "Dernière mise à jour des données : {date}",
    waitingFirst: "En attente de la première collecte automatique. En attendant, consultez les avis directement sur ",
    officialLink: "le portail officiel de l'emploi public (emploi-public.ma)",
    fetchError: "Impossible de charger les données. Vérifiez votre connexion, ou consultez ",
    results: "{n} concours affichés", noResults: "Aucun concours ne correspond à votre recherche et à vos filtres. Élargissez les critères.",
    noJobsYet: "Aucun concours publié dans nos données pour le moment. Cela ne signifie pas qu'il n'y en a pas au Maroc ; consultez la source officielle : ",
    positions: "Postes", deadline: "Date limite", examDate: "Date d'examen", published: "Publié le",
    city: "Ville", region: "Région", diplomas: "Diplômes", specialties: "Spécialités",
    grade: "Grade", age: "Âge", ageFrom: "de {n}", ageTo: "à {n}", ageUnit: "ans",
    lastVerified: "Dernière vérification", details: "Détails", officialSource: "Avis officiel",
    source: "Source", statusActive: "Actif", statusExpired: "Expiré", statusCancelled: "Annulé",
    endsToday: "Se termine aujourd'hui !", endsTomorrow: "Se termine demain", daysLeft: "Plus que {n} jours",
    favAdd: "Ajouter aux favoris", favRemove: "Retirer des favoris",
    noneYet: "Rien à afficher à partir des données actuelles.",
    catDiploma: "Par diplôme", catSpecialty: "Par spécialité", catCity: "Par ville",
    eligNoData: "Aucune donnée de concours à comparer à votre diplôme pour le moment. Revenez après la première collecte, ou consultez les avis officiels.",
    eligMatch: "Conforme aux conditions disponibles", eligCheck: "À vérifier", eligNo: "Condition non remplie",
    eligDisclaimer: "Résultats indicatifs, fondés sur les conditions présentes dans nos données ; aucune garantie d'admission, seul l'avis officiel fait foi.",
    rDiplomaOk: "Diplôme conforme à l'annonce : {v}",
    rDiplomaHigher: "Votre diplôme est supérieur au niveau annoncé ({v}) ; certains avis exigent le diplôme exact — vérifiez l'avis officiel.",
    rDiplomaLower: "Le niveau annoncé ({v}) est supérieur à votre diplôme d'après les données disponibles.",
    rDiplomaUnknown: "Diplôme requis absent de nos données pour ce concours — à vérifier dans l'avis officiel.",
    rDiplomaUnclear: "Comparaison automatique impossible avec l'annonce ({v}) — à vérifier.",
    rSpecOk: "Spécialité conforme à l'annonce : {v}",
    rSpecDiff: "Les spécialités annoncées ({v}) ne correspondent pas visiblement à la vôtre — des spécialités proches peuvent être acceptées, vérifiez l'avis.",
    rSpecUnknown: "Spécialités requises absentes de nos données — à vérifier.",
    rSpecMissing: "Vous n'avez pas saisi de spécialité ; spécialités annoncées : {v}",
    rAgeOk: "Âge dans la limite annoncée ({v}).",
    rAgeOut: "Âge hors de la limite annoncée ({v}).",
    rAgeUnknown: "Limite d'âge absente de nos données ou âge non saisi — à vérifier.",
    rCityMatch: "La ville correspond à votre préférence : {v}",
    rCityDiff: "Lieu annoncé ({v}) différent de votre ville préférée (préférence, pas une condition).",
    rFieldMatch: "Correspond à l'un de vos domaines préférés.",
    rExpUnknown: "Condition d'expérience absente de nos données — vérifiez l'avis officiel.",
    dataStatus: "État de la collecte : {v}"
  }
};

const $ = (id) => document.getElementById(id);
let lang = localStorage.getItem("cm_lang") === "fr" ? "fr" : "ar";
let jobs = [];
let updatedAt = null;
let loadFailed = false;
let favs = new Set(JSON.parse(localStorage.getItem("cm_favorites") || "[]"));

const t = (key, vars) => {
  let s = (I18N[lang] && I18N[lang][key]) || I18N.ar[key] || key;
  if (vars) for (const k in vars) s = s.replace("{" + k + "}", String(vars[k]));
  return s;
};
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
};
const safeUrl = (u) => {
  if (!u || typeof u !== "string") return null;
  try {
    const url = new URL(u);
    return (url.protocol === "https:" || url.protocol === "http:") ? url.href : null;
  } catch { return null; }
};
const parseDate = (v) => {
  if (!v) return null;
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? null : d;
};
const fmtDate = (d) => d ? new Intl.DateTimeFormat(lang === "fr" ? "fr-MA" : "ar-MA",
  { day: "numeric", month: "long", year: "numeric" }).format(d) : "";
const fmtDateTime = (d) => d ? new Intl.DateTimeFormat(lang === "fr" ? "fr-MA" : "ar-MA",
  { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }).format(d) : "";
const startOfDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const daysUntil = (d) => Math.round((startOfDay(d) - startOfDay(new Date())) / 86400000);

/* ---------- تطبيع البحث العربي/الفرنسي والمرادفات ---------- */
function normalize(s) {
  return String(s == null ? "" : s)
    .toLowerCase()
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[\u0640\u064b-\u065f\u0670]/g, "")
    .replace(/[إأآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي")
    .replace(/ؤ/g, "و").replace(/ئ/g, "ي")
    .replace(/[-_/،,;:()«»"']/g, " ")
    .replace(/\s+/g, " ").trim();
}
const SYNONYMS = [
  ["ماستر", "الماستر", "master", "bac+5"],
  ["إجازة", "الإجازة", "licence", "bac+3"],
  ["تقني متخصص", "technicien spécialisé"],
  ["تقني", "technicien", "bac+2"],
  ["القانون", "قانون", "droit"],
  ["بكالوريا", "البكالوريا", "bac", "baccalauréat"],
  ["دكتوراه", "الدكتوراه", "doctorat"],
  ["مهندس", "ingénieur"],
  ["الصحة", "صحة", "santé"],
  ["التعليم", "تعليم", "enseignement"],
  ["الإدارة", "إدارة", "administration"],
  ["الأمن", "أمن", "sécurité"]
].map((g) => g.map(normalize));
function alternatives(term) {
  for (const g of SYNONYMS) if (g.includes(term)) return g;
  return [term];
}
function matchesQuery(haystack, query) {
  let q = " " + normalize(query) + " ";
  if (!q.trim()) return true;
  const hay = " " + haystack + " ";
  /* عبارات مرادفة متعددة الكلمات أولاً (الأطول فالأقصر): تقني متخصص، technicien spécialisé… */
  const phrases = SYNONYMS.flatMap((g) => g.map((p) => [p, g]))
    .sort((a, b) => b[0].length - a[0].length);
  for (const [phrase, group] of phrases) {
    if (q.includes(" " + phrase + " ")) {
      if (!group.some((a) => hay.includes(a))) return false;
      q = q.split(" " + phrase + " ").join(" ");
    }
  }
  return q.trim().split(" ").filter(Boolean).every((tok) =>
    alternatives(tok).some((a) => hay.includes(a)));
}
function jobHaystack(j) {
  return normalize([j.title, j.organization, j.city, j.region, j.sector, j.category,
    j.grade, ...(j.diplomas || []), ...(j.specialties || [])].filter(Boolean).join(" "));
}

/* ---------- حالة المباراة ---------- */
function jobStatus(j) {
  if (j.status === "cancelled") return "cancelled";
  if (j.status === "expired") return "expired";
  const dl = parseDate(j.deadline);
  if (dl && daysUntil(dl) < 0) return "expired";
  return "active";
}
const isActive = (j) => jobStatus(j) === "active";
const jobKey = (j) => String(j.slug || j.id || ((j.title || "") + "|" + (j.organization || "")));
const activeJobs = () => jobs.filter(isActive);
const endingWithin = (n) => activeJobs().filter((j) => {
  const dl = parseDate(j.deadline);
  return dl && daysUntil(dl) >= 0 && daysUntil(dl) <= n;
});
function endOfWeek() {
  const now = startOfDay(new Date());
  const dow = (now.getDay() + 6) % 7; /* الاثنين = 0 */
  return new Date(now.getFullYear(), now.getMonth(), now.getDate() + (6 - dow));
}

/* ---------- اللغة والوضع الليلي ---------- */
function applyLang() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "fr" ? "ltr" : "rtl";
  document.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach((n) => { n.placeholder = t(n.dataset.i18nPh); });
  document.querySelectorAll("[data-i18n-aria]").forEach((n) => { n.setAttribute("aria-label", t(n.dataset.i18nAria)); });
  $("langBtn").textContent = lang === "fr" ? "العربية" : "Français";
  localStorage.setItem("cm_lang", lang);
}
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $("themeBtn").textContent = theme === "dark" ? "☀️" : "🌙";
  $("themeBtn").setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
  localStorage.setItem("cm_theme", theme);
}

/* ---------- العرض ---------- */
function officialLink(parent) {
  const a = el("a", null, t("officialLink"));
  a.href = "https://www.emploi-public.ma";
  a.target = "_blank"; a.rel = "noopener noreferrer";
  parent.append(a);
}
function renderUpdateStatus() {
  const box = $("updateStatus");
  box.replaceChildren();
  const d = parseDate(updatedAt);
  if (d) {
    box.textContent = t("updatedAt", { date: fmtDateTime(d) });
  } else if (loadFailed) {
    box.append(document.createTextNode(t("fetchError")));
    officialLink(box);
  } else {
    box.append(document.createTextNode(t("waitingFirst")));
    officialLink(box);
  }
  $("footerUpdate").textContent = d ? t("updatedAt", { date: fmtDateTime(d) }) : "";
}
function renderStats() {
  const act = activeJobs();
  $("statActive").textContent = String(act.length);
  $("statEnding").textContent = String(endingWithin(7).length);
  const pos = act.reduce((s, j) => s + (Number.isFinite(+j.positions) && j.positions != null ? +j.positions : 0), 0);
  $("statPositions").textContent = String(pos);
  $("statOrgs").textContent = String(new Set(act.map((j) => j.organization).filter(Boolean)).size);
}
function distinct(values) {
  return [...new Set(values.filter((v) => v != null && String(v).trim() !== "").map(String))]
    .sort((a, b) => a.localeCompare(b, lang === "fr" ? "fr" : "ar"));
}
function fillSelect(id, values) {
  const sel = $(id);
  const current = sel.value;
  sel.replaceChildren();
  const optAll = el("option", null, t("all")); optAll.value = "";
  sel.append(optAll);
  for (const v of values) { const o = el("option", null, v); o.value = v; sel.append(o); }
  if (values.includes(current)) sel.value = current;
}
function populateFilters() {
  fillSelect("fCity", distinct(jobs.map((j) => j.city)));
  fillSelect("fRegion", distinct(jobs.map((j) => j.region)));
  fillSelect("fDiploma", distinct(jobs.flatMap((j) => j.diplomas || [])));
  fillSelect("fSpecialty", distinct(jobs.flatMap((j) => j.specialties || [])));
  fillSelect("fOrg", distinct(jobs.map((j) => j.organization)));
  fillSelect("fSector", distinct(jobs.map((j) => j.sector || j.category)));
}
function deadlineBadge(j) {
  const dl = parseDate(j.deadline);
  if (!dl || !isActive(j)) return null;
  const n = daysUntil(dl);
  if (n < 0) return null;
  if (n === 0) return el("span", "badge badge-urgent", t("endsToday"));
  if (n === 1) return el("span", "badge badge-urgent", t("endsTomorrow"));
  if (n <= 7) return el("span", "badge badge-urgent", t("daysLeft", { n }));
  return el("span", "badge", t("daysLeft", { n }));
}
function metaRow(label, value) {
  const li = el("li");
  li.append(el("b", null, label + ": "), document.createTextNode(value));
  return li;
}
function jobCard(j) {
  const card = el("article", "card");
  const top = el("div", "card-top");
  const head = el("div");
  head.append(el("h3", null, j.title || "—"));
  if (j.organization) head.append(el("p", "org", j.organization));
  const key = jobKey(j);
  const favBtn = el("button", "fav-btn", favs.has(key) ? "♥" : "♡");
  favBtn.type = "button";
  favBtn.setAttribute("aria-pressed", favs.has(key) ? "true" : "false");
  favBtn.setAttribute("aria-label", favs.has(key) ? t("favRemove") : t("favAdd"));
  favBtn.addEventListener("click", () => {
    if (favs.has(key)) favs.delete(key); else favs.add(key);
    localStorage.setItem("cm_favorites", JSON.stringify([...favs]));
    renderAll();
  });
  top.append(head, favBtn);
  card.append(top);

  const badges = el("div", "badges");
  const st = jobStatus(j);
  badges.append(el("span", "badge badge-" + st,
    t(st === "active" ? "statusActive" : st === "expired" ? "statusExpired" : "statusCancelled")));
  const db = deadlineBadge(j);
  if (db) badges.append(db);
  if (j.sector || j.category) badges.append(el("span", "badge", j.sector || j.category));
  if (j.category && j.sector && j.category !== j.sector) badges.append(el("span", "badge", j.category));
  card.append(badges);

  const meta = el("ul", "meta");
  if (j.positions != null && Number.isFinite(+j.positions)) meta.append(metaRow(t("positions"), String(j.positions)));
  const dl = parseDate(j.deadline);
  if (dl) meta.append(metaRow(t("deadline"), fmtDate(dl)));
  const ex = parseDate(j.exam_date);
  if (ex) meta.append(metaRow(t("examDate"), fmtDate(ex)));
  const pub = parseDate(j.published_at);
  if (pub) meta.append(metaRow(t("published"), fmtDate(pub)));
  if (j.city) meta.append(metaRow(t("city"), j.city));
  if (j.region) meta.append(metaRow(t("region"), j.region));
  if (j.diplomas && j.diplomas.length) meta.append(metaRow(t("diplomas"), j.diplomas.join("، ")));
  if (j.specialties && j.specialties.length) meta.append(metaRow(t("specialties"), j.specialties.join("، ")));
  if (j.grade) meta.append(metaRow(t("grade"), j.grade));
  if (j.age_min != null || j.age_max != null) {
    const parts = [];
    if (j.age_min != null) parts.push(t("ageFrom", { n: j.age_min }));
    if (j.age_max != null) parts.push(t("ageTo", { n: j.age_max }));
    meta.append(metaRow(t("age"), parts.join(" ") + " " + t("ageUnit")));
  }
  const lv = parseDate(j.last_verified_at);
  if (lv) meta.append(metaRow(t("lastVerified"), fmtDate(lv)));
  if (meta.children.length) card.append(meta);

  const actions = el("div", "card-actions");
  if (j.slug) {
    const a = el("a", "btn btn-primary btn-small", t("details"));
    a.href = "/concours/" + encodeURIComponent(j.slug) + "/";
    actions.append(a);
  }
  const official = safeUrl(j.official_url);
  const source = safeUrl(j.source_url);
  if (official) {
    const a = el("a", j.slug ? "btn btn-ghost-dark btn-small" : "btn btn-primary btn-small", t("officialSource"));
    a.href = official; a.target = "_blank"; a.rel = "noopener noreferrer";
    actions.append(a);
  }
  if (source && source !== official) {
    const a = el("a", "btn btn-ghost-dark btn-small", t("source"));
    a.href = source; a.target = "_blank"; a.rel = "noopener noreferrer";
    actions.append(a);
  }
  if (actions.children.length) card.append(actions);
  return card;
}
function filteredJobs() {
  const q = $("searchInput").value;
  const city = $("fCity").value, region = $("fRegion").value;
  const diploma = $("fDiploma").value, specialty = $("fSpecialty").value;
  const org = $("fOrg").value, sector = $("fSector").value;
  const dlFilter = $("fDeadline").value;
  const minPos = parseInt($("fMinPos").value, 10);
  const favsOnly = $("fFavs").checked, showExpired = $("fExpired").checked;
  const eow = endOfWeek();
  return jobs.filter((j) => {
    if (!showExpired && !isActive(j)) return false;
    if (favsOnly && !favs.has(jobKey(j))) return false;
    if (city && j.city !== city) return false;
    if (region && j.region !== region) return false;
    if (diploma && !(j.diplomas || []).includes(diploma)) return false;
    if (specialty && !(j.specialties || []).includes(specialty)) return false;
    if (org && j.organization !== org) return false;
    if (sector && (j.sector || j.category) !== sector) return false;
    if (Number.isFinite(minPos) && minPos > 0 && !(j.positions != null && +j.positions >= minPos)) return false;
    if (dlFilter) {
      const dl = parseDate(j.deadline);
      if (!dl) return false;
      const n = daysUntil(dl);
      if (dlFilter === "today" && n !== 0) return false;
      if (dlFilter === "7" && !(n >= 0 && n <= 7)) return false;
      if (dlFilter === "week" && !(n >= 0 && startOfDay(dl) <= eow)) return false;
    }
    return matchesQuery(jobHaystack(j), q);
  }).sort((a, b) => {
    const da = parseDate(a.deadline), db = parseDate(b.deadline);
    if (da && db) return da - db;
    if (da) return -1;
    if (db) return 1;
    return 0;
  });
}
function renderJobs() {
  const list = filteredJobs();
  const grid = $("jobsGrid");
  grid.replaceChildren(...list.map(jobCard));
  $("resultsCount").textContent = t("results", { n: list.length });
  const empty = $("jobsEmpty");
  empty.replaceChildren();
  if (list.length === 0) {
    empty.hidden = false;
    if (jobs.length === 0) {
      empty.append(document.createTextNode(t("noJobsYet")));
      officialLink(empty);
    } else {
      empty.textContent = t("noResults");
    }
  } else {
    empty.hidden = true;
  }
}
function miniItem(j, sub) {
  const li = el("li");
  const label = j.title || "—";
  const official = safeUrl(j.official_url) || safeUrl(j.source_url);
  if (j.slug) {
    const a = el("a", null, label);
    a.href = "/concours/" + encodeURIComponent(j.slug) + "/";
    li.append(a);
  } else if (official) {
    const a = el("a", null, label);
    a.href = official; a.target = "_blank"; a.rel = "noopener noreferrer";
    li.append(a);
  } else {
    li.append(el("strong", null, label));
  }
  const parts = [j.organization, sub].filter(Boolean);
  if (parts.length) li.append(el("small", null, parts.join(" · ")));
  return li;
}
function fillMini(id, list, subFn) {
  const ul = $(id);
  ul.replaceChildren();
  if (!list.length) { ul.append(el("li", "mini-empty", t("noneYet"))); return; }
  for (const j of list.slice(0, 5)) ul.append(miniItem(j, subFn(j)));
}
function renderPanels() {
  const act = activeJobs();
  const byPublished = [...act].sort((a, b) =>
    (parseDate(b.published_at) || 0) - (parseDate(a.published_at) || 0));
  fillMini("latestList", byPublished, (j) => {
    const p = parseDate(j.published_at);
    return p ? t("published") + ": " + fmtDate(p) : "";
  });
  const byDeadline = act.filter((j) => parseDate(j.deadline))
    .sort((a, b) => parseDate(a.deadline) - parseDate(b.deadline));
  fillMini("endingList", byDeadline, (j) => t("deadline") + ": " + fmtDate(parseDate(j.deadline)));
  const eow = endOfWeek();
  const todayWeek = byDeadline.filter((j) => {
    const dl = parseDate(j.deadline);
    return daysUntil(dl) >= 0 && startOfDay(dl) <= eow;
  });
  fillMini("todayWeekList", todayWeek, (j) => t("deadline") + ": " + fmtDate(parseDate(j.deadline)));

  const orgsBox = $("orgsList");
  orgsBox.replaceChildren();
  const orgCounts = new Map();
  for (const j of act) if (j.organization) orgCounts.set(j.organization, (orgCounts.get(j.organization) || 0) + 1);
  if (!orgCounts.size) orgsBox.append(el("p", "mini-empty", t("noneYet")));
  for (const [org, n] of [...orgCounts.entries()].sort((a, b) => b[1] - a[1])) {
    const b = el("button", "chip-dark", org + " (" + n + ")");
    b.type = "button";
    b.addEventListener("click", () => { $("fOrg").value = org; renderJobs(); $("jobs").scrollIntoView({ behavior: "smooth" }); });
    orgsBox.append(b);
  }

  const cats = $("categories");
  cats.replaceChildren();
  const groups = [
    [t("catDiploma"), distinct(act.flatMap((j) => j.diplomas || [])), "fDiploma"],
    [t("catSpecialty"), distinct(act.flatMap((j) => j.specialties || [])), "fSpecialty"],
    [t("catCity"), distinct(act.map((j) => j.city)), "fCity"]
  ];
  let anyCat = false;
  for (const [label, values, selectId] of groups) {
    if (!values.length) continue;
    anyCat = true;
    const g = el("div", "cat-group");
    g.append(el("h3", null, label));
    const row = el("div", "chip-row");
    for (const v of values.slice(0, 24)) {
      const b = el("button", "chip-dark", v);
      b.type = "button";
      b.addEventListener("click", () => { $(selectId).value = v; renderJobs(); $("jobs").scrollIntoView({ behavior: "smooth" }); });
      row.append(b);
    }
    g.append(row);
    cats.append(g);
  }
  if (!anyCat) cats.append(el("p", "empty", t("noneYet")));

  const cal = $("deadlineCalendar");
  cal.replaceChildren();
  const upcoming = byDeadline.filter((j) => daysUntil(parseDate(j.deadline)) >= 0).slice(0, 10);
  if (!upcoming.length) {
    const li = el("li", "mini-empty", t("noneYet"));
    cal.append(li);
  }
  for (const j of upcoming) {
    const dl = parseDate(j.deadline);
    const li = el("li");
    const dateBox = el("div", "cal-date");
    dateBox.append(el("strong", null, String(dl.getDate())));
    dateBox.append(el("small", null,
      new Intl.DateTimeFormat(lang === "fr" ? "fr-MA" : "ar-MA", { month: "short", year: "numeric" }).format(dl)));
    const body = el("div");
    const official = safeUrl(j.official_url) || safeUrl(j.source_url);
    if (j.slug) {
      const a = el("a", null, j.title || "—");
      a.href = "/concours/" + encodeURIComponent(j.slug) + "/";
      body.append(a);
    } else if (official) {
      const a = el("a", null, j.title || "—");
      a.href = official; a.target = "_blank"; a.rel = "noopener noreferrer";
      body.append(a);
    } else body.append(el("strong", null, j.title || "—"));
    const n = daysUntil(dl);
    body.append(el("small", null,
      [j.organization, n === 0 ? t("endsToday") : t("daysLeft", { n })].filter(Boolean).join(" · ")));
    li.append(dateBox, body);
    cal.append(li);
  }
}
function renderFavs() {
  const list = jobs.filter((j) => favs.has(jobKey(j)));
  $("favsGrid").replaceChildren(...list.map(jobCard));
  $("favsEmpty").hidden = list.length > 0;
}
function renderAll() {
  renderUpdateStatus();
  renderStats();
  renderJobs();
  renderPanels();
  renderFavs();
}

/* ---------- أداة الأهلية ---------- */
const LEVELS = {
  "bac": { rank: 0, terms: ["بكالوريا", "bac"] },
  "technicien": { rank: 2, terms: ["تقني", "technicien", "bac+2"] },
  "technicien-specialise": { rank: 2, terms: ["تقني متخصص", "technicien spécialisé"] },
  "licence": { rank: 3, terms: ["إجازة", "licence", "bac+3"] },
  "master": { rank: 5, terms: ["ماستر", "master", "bac+5"] },
  "ingenieur": { rank: 5, terms: ["مهندس", "ingénieur"] },
  "doctorat": { rank: 8, terms: ["دكتوراه", "doctorat"] },
  "autre": { rank: null, terms: [] }
};
function diplomaRank(text) {
  const s = normalize(text);
  if (/دكتوراه|doctorat/.test(s)) return 8;
  if (/ماستر|master|bac\+5/.test(s)) return 5;
  if (/مهندس|ingenieur/.test(s)) return 5;
  if (/اجازه|licence|bac\+3/.test(s)) return 3;
  if (/تقني متخصص|technicien specialise/.test(s)) return 2;
  if (/تقني|technicien|bac\+2/.test(s)) return 2;
  if (/بكالوريا|\bbac\b/.test(s)) return 0;
  return null;
}
function evaluateEligibility(j, profile) {
  const reasons = []; /* {kind: ok|check|no|info, text} */
  const level = LEVELS[profile.level] || LEVELS.autre;
  /* الشهادة */
  const diplomas = (j.diplomas || []).filter(Boolean);
  if (!diplomas.length) {
    reasons.push({ kind: "check", text: t("rDiplomaUnknown") });
  } else {
    const joined = normalize(diplomas.join(" "));
    const exact = level.terms.some((term) => joined.includes(normalize(term))) ||
      (profile.diploma && matchesQuery(joined, profile.diploma));
    if (exact) {
      reasons.push({ kind: "ok", text: t("rDiplomaOk", { v: diplomas.join("، ") }) });
    } else {
      const ranks = diplomas.map(diplomaRank).filter((r) => r != null);
      if (level.rank == null || !ranks.length) {
        reasons.push({ kind: "check", text: t("rDiplomaUnclear", { v: diplomas.join("، ") }) });
      } else if (level.rank < Math.min(...ranks)) {
        reasons.push({ kind: "no", text: t("rDiplomaLower", { v: diplomas.join("، ") }) });
      } else if (level.rank > Math.max(...ranks)) {
        reasons.push({ kind: "check", text: t("rDiplomaHigher", { v: diplomas.join("، ") }) });
      } else {
        reasons.push({ kind: "check", text: t("rDiplomaUnclear", { v: diplomas.join("، ") }) });
      }
    }
  }
  /* التخصص */
  const specs = (j.specialties || []).filter(Boolean);
  if (!specs.length) {
    reasons.push({ kind: "check", text: t("rSpecUnknown") });
  } else if (!profile.specialty) {
    reasons.push({ kind: "check", text: t("rSpecMissing", { v: specs.join("، ") }) });
  } else if (matchesQuery(normalize(specs.join(" ")), profile.specialty)) {
    reasons.push({ kind: "ok", text: t("rSpecOk", { v: specs.join("، ") }) });
  } else {
    reasons.push({ kind: "check", text: t("rSpecDiff", { v: specs.join("، ") }) });
  }
  /* السن */
  if (j.age_min != null || j.age_max != null) {
    const range = [j.age_min != null ? t("ageFrom", { n: j.age_min }) : "",
      j.age_max != null ? t("ageTo", { n: j.age_max }) : ""].filter(Boolean).join(" ");
    if (profile.age == null) {
      reasons.push({ kind: "check", text: t("rAgeUnknown") });
    } else if ((j.age_min != null && profile.age < j.age_min) ||
               (j.age_max != null && profile.age > j.age_max)) {
      reasons.push({ kind: "no", text: t("rAgeOut", { v: range }) });
    } else {
      reasons.push({ kind: "ok", text: t("rAgeOk", { v: range }) });
    }
  } else {
    reasons.push({ kind: "check", text: t("rAgeUnknown") });
  }
  /* تفضيلات: لا تُسقط الأهلية */
  if (profile.city && (j.city || j.region)) {
    const place = [j.city, j.region].filter(Boolean).join("، ");
    reasons.push(matchesQuery(normalize(place), profile.city)
      ? { kind: "info", text: t("rCityMatch", { v: place }) }
      : { kind: "info", text: t("rCityDiff", { v: place }) });
  }
  if (profile.fields.length &&
      profile.fields.some((f) => f.split(" ").some((w) => matchesQuery(jobHaystack(j), w)))) {
    reasons.push({ kind: "info", text: t("rFieldMatch") });
  }
  if (profile.experience != null) {
    reasons.push({ kind: "check", text: t("rExpUnknown") });
  }
  const cls = reasons.some((r) => r.kind === "no") ? "no"
    : reasons.some((r) => r.kind === "check") ? "check" : "match";
  return { job: j, reasons, cls };
}
function runEligibility(ev) {
  ev.preventDefault();
  const box = $("eligResults");
  box.replaceChildren();
  const act = activeJobs();
  if (!act.length) {
    box.append(el("p", "empty", t("eligNoData")));
    return;
  }
  const ageVal = parseInt($("eAge").value, 10);
  const expVal = parseInt($("eExp").value, 10);
  const profile = {
    level: $("eLevel").value,
    diploma: $("eDiploma").value.trim(),
    specialty: $("eSpecialty").value.trim(),
    age: Number.isFinite(ageVal) ? ageVal : null,
    city: $("eCity").value.trim(),
    experience: Number.isFinite(expVal) ? expVal : null,
    fields: [...document.querySelectorAll('input[name="eField"]:checked')].map((n) => n.value)
  };
  const results = act.map((j) => evaluateEligibility(j, profile));
  const icons = { ok: "✓ ", check: "؟ ", no: "✗ ", info: "ℹ " };
  for (const [cls, label] of [["match", t("eligMatch")], ["check", t("eligCheck")], ["no", t("eligNo")]]) {
    const group = results.filter((r) => r.cls === cls);
    if (!group.length) continue;
    const section = el("div", "elig-group");
    section.append(el("h3", null, label + " (" + group.length + ")"));
    for (const r of group) {
      const item = el("div", "elig-item " + cls);
      const official = safeUrl(r.job.official_url) || safeUrl(r.job.source_url);
      const h = el("h4");
      if (r.job.slug) {
        const a = el("a", null, r.job.title || "—");
        a.href = "/concours/" + encodeURIComponent(r.job.slug) + "/";
        h.append(a);
      } else if (official) {
        const a = el("a", null, r.job.title || "—");
        a.href = official; a.target = "_blank"; a.rel = "noopener noreferrer";
        h.append(a);
      } else h.textContent = r.job.title || "—";
      item.append(h);
      if (r.job.organization) item.append(el("small", null, r.job.organization));
      const ul = el("ul");
      for (const reason of r.reasons) ul.append(el("li", null, icons[reason.kind] + reason.text));
      item.append(ul);
      section.append(item);
    }
    box.append(section);
  }
  box.append(el("p", "empty", t("eligDisclaimer")));
}

/* ---------- تحميل البيانات ---------- */
async function loadData() {
  $("updateStatus").textContent = t("loading");
  try {
    const res = await fetch("/jobs.json", { headers: { Accept: "application/json" } });
    if (!res.ok) throw new Error("jobs.json " + res.status);
    const data = await res.json();
    if (Array.isArray(data)) { jobs = data; updatedAt = null; }
    else {
      jobs = Array.isArray(data.jobs) ? data.jobs : [];
      updatedAt = data.updated_at || null;
    }
    loadFailed = false;
  } catch {
    jobs = []; updatedAt = null; loadFailed = true;
  }
  populateFilters();
  renderAll();
  /* حالة الجلب اختيارية: غيابها لا يكسر شيئاً */
  try {
    const res = await fetch("/data-status.json", { headers: { Accept: "application/json" } });
    if (res.ok) {
      const st = await res.json();
      const parts = [];
      if (st && typeof st === "object") {
        if (st.status) parts.push(String(st.status));
        const when = parseDate(st.updated_at || st.last_run_at || st.last_checked_at);
        if (when) parts.push(fmtDateTime(when));
        if (st.message || st.note) parts.push(String(st.message || st.note));
      }
      if (parts.length) $("dataStatus").textContent = t("dataStatus", { v: parts.join(" · ") });
    }
  } catch { /* اختياري */ }
}

/* ---------- PWA ---------- */
function registerSW() {
  if (!("serviceWorker" in navigator)) return;
  navigator.serviceWorker.register("/sw.js").then((reg) => {
    reg.addEventListener("updatefound", () => {
      const worker = reg.installing;
      if (!worker) return;
      worker.addEventListener("statechange", () => {
        if (worker.state === "installed" && navigator.serviceWorker.controller) {
          $("swToast").hidden = false;
          $("swReload").onclick = () => {
            const waiting = reg.waiting || worker;
            waiting.postMessage({ type: "SKIP_WAITING" });
          };
        }
      });
    });
  }).catch(() => { /* الموقع يعمل دون SW أيضاً */ });
  let reloading = false;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (reloading) return;
    reloading = true;
    location.reload();
  });
}

/* ---------- التهيئة ---------- */
function init() {
  const savedTheme = localStorage.getItem("cm_theme");
  applyTheme(savedTheme === "dark" || savedTheme === "light" ? savedTheme
    : (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  applyLang();
  $("langBtn").addEventListener("click", () => {
    lang = lang === "fr" ? "ar" : "fr";
    applyLang();
    populateFilters();
    renderAll();
  });
  $("themeBtn").addEventListener("click", () => {
    applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  });
  $("searchForm").addEventListener("submit", (ev) => {
    ev.preventDefault();
    renderJobs();
    $("jobs").scrollIntoView({ behavior: "smooth" });
  });
  $("searchInput").addEventListener("input", renderJobs);
  // Support ?q= deep links (SearchAction schema / shared searches).
  const qParam = new URLSearchParams(location.search).get("q");
  if (qParam) $("searchInput").value = qParam.slice(0, 120);
  document.querySelectorAll("[data-quick]").forEach((b) => {
    b.addEventListener("click", () => {
      $("searchInput").value = b.dataset.quick;
      renderJobs();
      $("jobs").scrollIntoView({ behavior: "smooth" });
    });
  });
  for (const id of ["fCity", "fRegion", "fDiploma", "fSpecialty", "fOrg", "fSector",
                    "fDeadline", "fMinPos", "fFavs", "fExpired"]) {
    $(id).addEventListener("change", renderJobs);
    $(id).addEventListener("input", renderJobs);
  }
  $("resetFilters").addEventListener("click", () => {
    $("filters").reset();
    $("searchInput").value = "";
    renderJobs();
  });
  $("eligForm").addEventListener("submit", runEligibility);
  loadData();
  registerSW();
}
document.addEventListener("DOMContentLoaded", init);
