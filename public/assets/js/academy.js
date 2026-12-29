/* Concours Maroc — Academy
   QCM تدريبي أصلي يعمل محلياً بالكامل.
   التصحيح: فوري (شرح بعد كل سؤال) أو في النهاية، يختاره المستخدم.
   المؤقّت: اختياري، 60 ثانية لكل سؤال كمجموع معروض، وعند انتهائه يُسلَّم تلقائياً. */
(function () {
  "use strict";

  /* ---------- الوضع الليلي (مفتاح مشترك محتمل مع الرئيسية) ---------- */
  var themeBtn = document.getElementById("themeToggle");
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

  /* إخفاء الشعار إن لم يكن موجوداً بعد (ينشئه فريق آخر) */
  var logo = document.getElementById("brandLogo");
  if (logo) logo.addEventListener("error", function () { logo.style.display = "none"; });

  var QUESTIONS = window.CM_QUESTIONS || [];
  var CATS = window.CM_CATEGORIES || {};
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function fmtTime(sec) {
    sec = Math.max(0, Math.round(sec));
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  /* ================= سؤال اليوم ================= */
  function todayKey(d) {
    d = d || new Date();
    return d.getFullYear() + "-" + (d.getMonth() + 1) + "-" + d.getDate();
  }
  function dailyQuestion() {
    var key = todayKey();
    var hash = 0;
    for (var i = 0; i < key.length; i++) hash = (hash * 31 + key.charCodeAt(i)) >>> 0;
    return QUESTIONS[hash % QUESTIONS.length];
  }
  function renderDaily() {
    var box = $("dailyBox");
    box.replaceChildren();
    if (!QUESTIONS.length) { box.appendChild(el("p", "error-msg", "بنك الأسئلة غير متاح حالياً.")); return; }
    var now = new Date();
    $("dailyDate").textContent = "سؤال " + now.toLocaleDateString("ar-MA", { weekday: "long", day: "numeric", month: "long", year: "numeric" }) + " — يتغيّر كل يوم، وإجابتك تُحفظ على جهازك.";
    var q = dailyQuestion();
    var saved = null;
    try { saved = JSON.parse(localStorage.getItem("cm_daily") || "null"); } catch (e) {}
    var answered = saved && saved.date === todayKey() && saved.qid === q.id;

    box.appendChild(el("span", "q-cat", CATS[q.cat] || q.cat));
    var qt = el("p", "q-text", q.q);
    if (q.cat === "french") { qt.dir = "ltr"; qt.lang = "fr"; }
    box.appendChild(qt);
    var choices = el("div", "choices");
    var feedback = el("div", "feedback");
    feedback.setAttribute("aria-live", "polite");

    function showResult(chosen) {
      var ok = chosen === q.answer;
      Array.prototype.forEach.call(choices.children, function (btn, i) {
        btn.disabled = true;
        if (i === q.answer) btn.classList.add("correct");
        else if (i === chosen) btn.classList.add("wrong");
      });
      feedback.className = "feedback " + (ok ? "ok" : "bad");
      feedback.replaceChildren(
        el("strong", null, ok ? "✅ إجابة صحيحة! أحسنت." : "❌ إجابة غير صحيحة. الإجابة الصحيحة: " + q.choices[q.answer]),
        el("p", null, "💡 " + q.explain),
        el("p", "muted", "عد غداً لسؤال جديد، أو تدرّب الآن باختبار كامل أسفله.")
      );
    }
    q.choices.forEach(function (c, i) {
      var b = el("button", "choice", c);
      b.type = "button";
      if (q.cat === "french") { b.dir = "ltr"; b.lang = "fr"; b.style.textAlign = "left"; }
      b.addEventListener("click", function () {
        try { localStorage.setItem("cm_daily", JSON.stringify({ date: todayKey(), qid: q.id, chosen: i })); } catch (e) {}
        showResult(i);
      });
      choices.appendChild(b);
    });
    box.appendChild(choices);
    box.appendChild(feedback);
    if (answered) showResult(saved.chosen);
  }

  /* ================= التتبّع المحلي ================= */
  function loadStats() {
    try {
      var s = JSON.parse(localStorage.getItem("cm_academy_stats") || "null");
      if (s && typeof s.attempts === "number") return s;
    } catch (e) {}
    return { attempts: 0, bestPercent: null, last: [] };
  }
  function saveStats(s) { try { localStorage.setItem("cm_academy_stats", JSON.stringify(s)); } catch (e) {} }
  function renderStats() {
    var s = loadStats();
    $("statAttempts").textContent = String(s.attempts);
    $("statBest").textContent = s.bestPercent == null ? "—" : s.bestPercent + "٪";
    var last = s.last && s.last[0];
    $("statLast").textContent = last ? last.score + "/" + last.total : "—";
    var box = $("lastResults");
    box.replaceChildren();
    if (s.last && s.last.length) {
      box.appendChild(el("h3", null, "آخر النتائج"));
      var ul = el("ul");
      s.last.slice(0, 5).forEach(function (r) {
        var d = new Date(r.date);
        ul.appendChild(el("li", null,
          d.toLocaleDateString("ar-MA") + " — " + (r.catLabel || "مختلط") + ": " +
          r.score + "/" + r.total + " (" + r.percent + "٪)"));
      });
      box.appendChild(ul);
    }
  }
  $("resetStatsBtn").addEventListener("click", function () {
    try { localStorage.removeItem("cm_academy_stats"); } catch (e) {}
    renderStats();
  });

  /* ================= الاختبار ================= */
  var quiz = null; // {items:[{q, chosen}], idx, mode, timerId, remain, startedAt, catLabel}

  function startQuiz() {
    var cat = $("catSelect").value;
    var count = parseInt($("countSelect").value, 10);
    var mode = $("modeSelect").value;
    var useTimer = $("timerSelect").value === "on";
    var pool = cat === "mixed" ? QUESTIONS : QUESTIONS.filter(function (q) { return q.cat === cat; });
    if (!pool.length) return;
    var picked = shuffle(pool).slice(0, Math.min(count, pool.length));
    quiz = {
      items: picked.map(function (q) { return { q: q, chosen: null }; }),
      idx: 0, mode: mode,
      catLabel: cat === "mixed" ? "مختلط" : (CATS[cat] || cat),
      remain: useTimer ? picked.length * 60 : null,
      timerId: null, startedAt: Date.now(), locked: false
    };
    $("setupCard").hidden = true;
    $("resultCard").hidden = true;
    $("quizCard").hidden = false;
    if (useTimer) {
      paintTimer();
      quiz.timerId = setInterval(function () {
        quiz.remain--;
        paintTimer();
        if (quiz.remain <= 0) finishQuiz(true);
      }, 1000);
    } else {
      $("quizTimer").textContent = "بدون مؤقّت";
      $("quizTimer").classList.remove("low");
    }
    renderQuestion();
    $("quizCard").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  function paintTimer() {
    var t = $("quizTimer");
    t.textContent = "⏱️ الوقت المتبقي: " + fmtTime(quiz.remain);
    t.classList.toggle("low", quiz.remain <= 30);
  }

  function renderQuestion() {
    var item = quiz.items[quiz.idx];
    var q = item.q;
    quiz.locked = false;
    $("quizProgressText").textContent = "السؤال " + (quiz.idx + 1) + " من " + quiz.items.length + " — " + quiz.catLabel;
    var pct = Math.round((quiz.idx / quiz.items.length) * 100);
    $("quizProgressFill").style.width = pct + "%";
    $("quizProgressBar").setAttribute("aria-valuenow", String(pct));
    $("qCat").textContent = CATS[q.cat] || q.cat;
    var qt = $("qText");
    qt.textContent = q.q;
    if (q.cat === "french") { qt.dir = "ltr"; qt.lang = "fr"; } else { qt.dir = "rtl"; qt.lang = "ar"; }
    $("qFeedback").replaceChildren();
    $("qFeedback").className = "feedback";
    var next = $("nextBtn");
    next.disabled = true;
    next.textContent = quiz.idx === quiz.items.length - 1 ? "عرض النتيجة" : "السؤال الموالي";

    var box = $("qChoices");
    box.replaceChildren();
    q.choices.forEach(function (c, i) {
      var b = el("button", "choice", c);
      b.type = "button";
      b.setAttribute("aria-pressed", "false");
      if (q.cat === "french") { b.dir = "ltr"; b.lang = "fr"; b.style.textAlign = "left"; }
      b.addEventListener("click", function () { choose(i); });
      box.appendChild(b);
    });
    var first = box.querySelector(".choice");
    if (first) first.focus();
  }

  function choose(i) {
    if (!quiz || quiz.locked) return;
    var item = quiz.items[quiz.idx];
    item.chosen = i;
    var buttons = $("qChoices").children;
    Array.prototype.forEach.call(buttons, function (btn, j) {
      btn.classList.toggle("selected", j === i);
      btn.setAttribute("aria-pressed", j === i ? "true" : "false");
    });
    $("nextBtn").disabled = false;
    if (quiz.mode === "immediate") {
      quiz.locked = true;
      var q = item.q, ok = i === q.answer;
      Array.prototype.forEach.call(buttons, function (btn, j) {
        btn.disabled = true;
        btn.classList.remove("selected");
        if (j === q.answer) btn.classList.add("correct");
        else if (j === i) btn.classList.add("wrong");
      });
      var fb = $("qFeedback");
      fb.className = "feedback " + (ok ? "ok" : "bad");
      fb.replaceChildren(
        el("strong", null, ok ? "✅ صحيح!" : "❌ غير صحيح. الإجابة الصحيحة: " + q.choices[q.answer]),
        el("p", null, "💡 " + q.explain)
      );
      $("nextBtn").focus();
    }
  }

  $("nextBtn").addEventListener("click", function () {
    if (!quiz) return;
    if (quiz.idx < quiz.items.length - 1) { quiz.idx++; renderQuestion(); }
    else finishQuiz(false);
  });
  $("quitBtn").addEventListener("click", function () { if (quiz) finishQuiz(false); });
  $("startBtn").addEventListener("click", startQuiz);
  $("againBtn").addEventListener("click", startQuiz);
  $("changeBtn").addEventListener("click", function () {
    $("resultCard").hidden = true;
    $("setupCard").hidden = false;
    $("setupCard").scrollIntoView({ behavior: "smooth" });
  });

  function finishQuiz(timedOut) {
    if (!quiz) return;
    if (quiz.timerId) clearInterval(quiz.timerId);
    var total = quiz.items.length;
    var score = quiz.items.filter(function (it) { return it.chosen === it.q.answer; }).length;
    var percent = total ? Math.round((score / total) * 100) : 0;
    var elapsed = Math.round((Date.now() - quiz.startedAt) / 1000);

    /* حفظ التتبّع */
    var s = loadStats();
    s.attempts++;
    if (s.bestPercent == null || percent > s.bestPercent) s.bestPercent = percent;
    s.last = [{ date: new Date().toISOString(), score: score, total: total, percent: percent, catLabel: quiz.catLabel }]
      .concat(s.last || []).slice(0, 10);
    saveStats(s);
    renderStats();

    /* عرض النتيجة */
    $("quizCard").hidden = true;
    $("resultCard").hidden = false;
    var sum = $("resultSummary");
    sum.replaceChildren();
    var msg = percent >= 80 ? "ممتاز! مستواك قوي في هذا التصنيف. 🌟"
      : percent >= 50 ? "جيّد، واصل التدرّب وراجع الأخطاء أسفله. 💪"
      : "بداية طيبة — راجع الشروحات وأعد المحاولة، التكرار يصنع الإتقان. 🌱";
    sum.appendChild(el("p", null, ""));
    sum.firstChild.appendChild(el("span", "big-num", score + " / " + total));
    sum.firstChild.appendChild(document.createTextNode("  (" + percent + "٪) — " + quiz.catLabel));
    sum.appendChild(el("p", null, msg));
    sum.appendChild(el("p", "muted",
      (timedOut ? "انتهى الوقت وسُلّم الاختبار تلقائياً. " : "") +
      "المدة المستغرقة: " + fmtTime(elapsed) + "."));

    var review = $("reviewBox");
    review.replaceChildren();
    var mistakes = quiz.items.filter(function (it) { return it.chosen !== it.q.answer; });
    if (!mistakes.length) {
      review.appendChild(el("p", null, "🎉 لا أخطاء! أجبت عن كل الأسئلة بشكل صحيح."));
    } else {
      mistakes.forEach(function (it) {
        var q = it.q;
        var card = el("div", "review-item");
        card.appendChild(el("span", "q-cat", CATS[q.cat] || q.cat));
        var qt = el("p", "q-text", q.q);
        if (q.cat === "french") { qt.dir = "ltr"; qt.lang = "fr"; }
        card.appendChild(qt);
        card.appendChild(el("p", "your", "إجابتك: " + (it.chosen == null ? "لم تُجب" : q.choices[it.chosen])));
        card.appendChild(el("p", "right", "الإجابة الصحيحة: " + q.choices[q.answer]));
        card.appendChild(el("p", null, "💡 " + q.explain));
        review.appendChild(card);
      });
    }
    quiz = null;
    $("resultCard").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  renderDaily();
  renderStats();
})();
