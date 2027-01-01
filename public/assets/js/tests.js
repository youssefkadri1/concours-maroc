/* Concours Maroc — اختبارات QCM: مسطرة مدنية صعبة + محاكاة مباراة المحاماة بالتنقيط الكندي
   وضع التدريب: شرح مفصل فوري بعد كل جواب. وضع الامتحان: مؤقت، تنقيط كندي (+1/−1/0)،
   الشرح المفصل في مراجعة النتائج بعد التسليم. */
(function () {
  "use strict";
  var DATA_URL = document.body.dataset.data || "/assets/questions.json";
  var MODE_PAGE = document.body.dataset.page || "sections"; // sections | bar
  var $ = function (id) { return document.getElementById(id); };
  var LETTERS = ["أ", "ب", "ج", "د"];
  var bank = [], sections = [];
  var quiz = null; // {qs, answers[], idx, mode:'train'|'exam', canadian, deadline, timerId, sectionAr}

  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function shuffle(a) { a = a.slice(); for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function fmt(sec) { sec = Math.max(0, Math.round(sec)); var h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60; return (h ? h + ":" : "") + (m < 10 && h ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s; }

  fetch(DATA_URL).then(function (r) { return r.json(); }).then(function (d) {
    bank = d.questions || d;
    var seen = {};
    bank.forEach(function (q) { if (!seen[q.section]) { seen[q.section] = { key: q.section, ar: q.section_ar, count: 0 }; sections.push(seen[q.section]); } seen[q.section].count++; });
    if (MODE_PAGE === "bar") renderBarIntro(); else renderSections();
  }).catch(function () { $("app").appendChild(el("p", "card", "تعذر تحميل بنك الأسئلة حالياً.")); });

  function renderSections() {
    var app = $("app"); app.replaceChildren();
    app.appendChild(el("h2", null, "اختر القسم"));
    var grid = el("div", "grid");
    sections.forEach(function (s) {
      var c = el("div", "card section-card");
      c.appendChild(el("h3", null, s.ar));
      c.appendChild(el("p", "meta", s.count + " سؤالاً صعباً — شرح مفصل لكل جواب مع المادة المرجعية"));
      var b = el("button", "btn", "ابدأ الاختبار"); b.type = "button";
      b.addEventListener("click", function () { setupQuiz(s); });
      c.appendChild(b); grid.appendChild(c);
    });
    var all = el("div", "card section-card");
    all.appendChild(el("h3", null, "اختبار شامل — كل الأقسام"));
    all.appendChild(el("p", "meta", bank.length + " سؤالاً من القانون 58.25 كاملاً"));
    var ba = el("button", "btn", "ابدأ الاختبار"); ba.type = "button";
    ba.addEventListener("click", function () { setupQuiz({ key: "all", ar: "اختبار شامل", count: bank.length }); });
    all.appendChild(ba); grid.appendChild(all);
    app.appendChild(grid);
  }

  function renderBarIntro() {
    var app = $("app"); app.replaceChildren();
    var c = el("div", "card");
    c.appendChild(el("h2", null, "محاكاة مباراة المحاماة — التنقيط الكندي"));
    var p = el("p", null, "الامتحان الحقيقي: اختباران كتابيان QCM، 80 سؤالاً لكل اختبار في 3 ساعات (الصباحي: منظومة العدالة والمسطرة المدنية والمسطرة الجنائية؛ المسائي: الالتزامات والعقود والقانون الجنائي والمادة الإدارية)، والنجاح في الكتابي بمعدل 80/160 على الأقل.");
    c.appendChild(p);
    c.appendChild(el("p", null, "التنقيط الكندي: جواب صحيح +1، جواب خاطئ −1، ترك السؤال فارغاً 0. الخطأ يلغي صواباً، فلا تخمّن عشوائياً."));
    c.appendChild(el("p", "meta", "هذه المحاكاة تسحب 80 سؤالاً صعباً من بنك قانون المسطرة المدنية 58.25 بمدة 3 ساعات؛ عتبة النجاح فيها 40 نقطة صافية (نصف الأسئلة، موازاة لعتبة 80/160). الشرح المفصل يظهر في مراجعة النتائج بعد التسليم."));
    var b = el("button", "btn", "ابدأ المحاكاة — 80 سؤالاً / 3 ساعات"); b.type = "button";
    b.addEventListener("click", function () {
      startQuiz(shuffle(bank).slice(0, 80), "exam", true, 3 * 3600, "محاكاة مباراة المحاماة");
    });
    c.appendChild(b); app.appendChild(c);
  }

  function setupQuiz(section) {
    var pool = section.key === "all" ? bank : bank.filter(function (q) { return q.section === section.key; });
    var app = $("app"); app.replaceChildren();
    var c = el("div", "card");
    c.appendChild(el("h2", null, section.ar));
    c.appendChild(el("p", "meta", pool.length + " سؤالاً متاحاً في هذا القسم"));
    var row = el("div", "mode-row");
    [["train", "وضع التدريب — شرح مفصل فوري بعد كل جواب"], ["exam", "وضع الامتحان — مؤقت وتنقيط كندي، الشرح بعد التسليم"]].forEach(function (m, i) {
      var lab = el("label", "mode");
      var inp = document.createElement("input"); inp.type = "radio"; inp.name = "mode"; inp.value = m[0]; if (!i) inp.checked = true;
      lab.appendChild(inp); lab.appendChild(document.createTextNode(" " + m[1])); row.appendChild(lab);
    });
    c.appendChild(row);
    var row2 = el("div", "mode-row");
    [10, 20, 40].forEach(function (n, i) {
      if (n > pool.length) return;
      var lab = el("label", "mode");
      var inp = document.createElement("input"); inp.type = "radio"; inp.name = "count"; inp.value = n; if (i === 1) inp.checked = true;
      lab.appendChild(inp); lab.appendChild(document.createTextNode(" " + n + " سؤالاً")); row2.appendChild(lab);
    });
    var labAll = el("label", "mode");
    var inpAll = document.createElement("input"); inpAll.type = "radio"; inpAll.name = "count"; inpAll.value = pool.length;
    labAll.appendChild(inpAll); labAll.appendChild(document.createTextNode(" كل الأسئلة (" + pool.length + ")")); row2.appendChild(labAll);
    c.appendChild(row2);
    var b = el("button", "btn", "ابدأ"); b.type = "button";
    b.addEventListener("click", function () {
      var mode = document.querySelector("input[name=mode]:checked").value;
      var count = parseInt(document.querySelector("input[name=count]:checked").value, 10);
      var qs = shuffle(pool).slice(0, count);
      // امتحان القسم: دقيقتان وربع لكل سؤال (إيقاع 80 سؤالاً في 3 ساعات)
      startQuiz(qs, mode, mode === "exam", mode === "exam" ? Math.round(count * 135) : 0, section.ar);
    });
    c.appendChild(b);
    var back = el("button", "btn secondary", "رجوع للأقسام"); back.type = "button";
    back.addEventListener("click", renderSections);
    c.appendChild(document.createTextNode(" ")); c.appendChild(back);
    app.appendChild(c);
  }

  function startQuiz(qs, mode, canadian, seconds, title) {
    quiz = { qs: qs, answers: qs.map(function () { return -1; }), idx: 0, mode: mode, canadian: canadian, title: title, deadline: seconds ? Date.now() + seconds * 1000 : 0, timerId: null, revealed: false };
    if (seconds) {
      quiz.timerId = setInterval(function () {
        var left = (quiz.deadline - Date.now()) / 1000;
        var t = $("timer"); if (t) t.textContent = "⏱ " + fmt(left);
        if (left <= 0) finish();
      }, 500);
    }
    renderQuestion();
  }

  function explanationBox(q) {
    var box = el("div", "explain");
    box.appendChild(el("h4", null, "✅ علاش الجواب الصحيح صحيح؟ (" + LETTERS[q.answer_index] + ") — " + q.article));
    box.appendChild(el("p", null, q.explanation.correct));
    box.appendChild(el("h4", null, "❌ علاش الاختيارات الأخرى غلاطة؟"));
    var ul = el("ul");
    q.options.forEach(function (opt, i) {
      if (i === q.answer_index) return;
      var li = el("li");
      var strong = el("strong", null, LETTERS[i] + " — " + opt + ": ");
      li.appendChild(strong);
      li.appendChild(document.createTextNode((q.explanation.wrong && q.explanation.wrong[i]) || ""));
      ul.appendChild(li);
    });
    box.appendChild(ul);
    if (q.explanation.example) {
      box.appendChild(el("h4", null, "💡 مثال عملي / قاعدة للحفظ"));
      box.appendChild(el("p", null, q.explanation.example));
    }
    box.appendChild(el("p", "meta", "المرجع: " + (q.source_ref || q.article)));
    return box;
  }

  function renderQuestion() {
    var q = quiz.qs[quiz.idx];
    var app = $("app"); app.replaceChildren();
    var bar = el("div", "toolbar");
    bar.appendChild(el("strong", null, quiz.title + " — سؤال " + (quiz.idx + 1) + " / " + quiz.qs.length));
    if (quiz.deadline) { var t = el("span", "timer", "⏱ " + fmt((quiz.deadline - Date.now()) / 1000)); t.id = "timer"; bar.appendChild(t); }
    app.appendChild(bar);
    var prog = el("div", "progress"); var fill = el("div"); fill.style.width = ((quiz.idx) / quiz.qs.length * 100) + "%"; prog.appendChild(fill); app.appendChild(prog);

    var c = el("div", "card");
    var badges = el("p");
    badges.appendChild(el("span", "badge", q.section_ar));
    badges.appendChild(el("span", "badge hard", q.difficulty || "صعب"));
    badges.appendChild(el("span", "badge", q.article));
    c.appendChild(badges);
    c.appendChild(el("p", "q-text", q.question));
    var opts = el("div", "options");
    q.options.forEach(function (opt, i) {
      var b = el("button", "option", LETTERS[i] + ". " + opt); b.type = "button";
      if (quiz.answers[quiz.idx] === i) b.classList.add("selected");
      if (quiz.revealed) {
        if (i === q.answer_index) b.classList.add("correct");
        else if (quiz.answers[quiz.idx] === i) b.classList.add("wrong");
        b.disabled = true;
      }
      b.addEventListener("click", function () {
        quiz.answers[quiz.idx] = i;
        if (quiz.mode === "train") { quiz.revealed = true; }
        renderQuestion();
      });
      opts.appendChild(b);
    });
    c.appendChild(opts);
    if (quiz.mode === "train" && quiz.revealed) c.appendChild(explanationBox(q));
    app.appendChild(c);

    var nav = el("div", "toolbar");
    var prev = el("button", "btn secondary", "السابق"); prev.type = "button"; prev.disabled = quiz.idx === 0;
    prev.addEventListener("click", function () { quiz.idx--; quiz.revealed = quiz.mode === "train" && quiz.answers[quiz.idx] >= 0; renderQuestion(); });
    nav.appendChild(prev);
    if (quiz.mode === "exam") {
      var skip = el("button", "btn secondary", "اترك فارغاً (0)"); skip.type = "button";
      skip.addEventListener("click", function () { quiz.answers[quiz.idx] = -1; next(); });
      nav.appendChild(skip);
    }
    var nextBtn = el("button", "btn", quiz.idx === quiz.qs.length - 1 ? "إنهاء وتسليم" : "التالي"); nextBtn.type = "button";
    nextBtn.addEventListener("click", next);
    nav.appendChild(nextBtn);
    app.appendChild(nav);
    function next() {
      if (quiz.idx === quiz.qs.length - 1) { finish(); return; }
      quiz.idx++; quiz.revealed = quiz.mode === "train" && quiz.answers[quiz.idx] >= 0; renderQuestion();
    }
  }

  function finish() {
    if (quiz.timerId) clearInterval(quiz.timerId);
    var correct = 0, wrong = 0, blank = 0;
    quiz.qs.forEach(function (q, i) {
      if (quiz.answers[i] < 0) blank++;
      else if (quiz.answers[i] === q.answer_index) correct++;
      else wrong++;
    });
    var net = correct - wrong;
    var app = $("app"); app.replaceChildren();
    var c = el("div", "card");
    c.appendChild(el("h2", null, "النتيجة — " + quiz.title));
    if (quiz.canadian) {
      var passMark = Math.ceil(quiz.qs.length / 2);
      var big = el("p", "score-big " + (net >= passMark ? "pass" : "fail"), net + " / " + quiz.qs.length);
      c.appendChild(big);
      c.appendChild(el("p", null, "التنقيط الكندي: صحيح +" + correct + "، خاطئ −" + wrong + "، فارغ " + blank + " (0). النقطة الصافية = " + correct + " − " + wrong + " = " + net + ". عتبة النجاح في هذه المحاكاة: " + passMark + " — " + (net >= passMark ? "ناجح ✅" : "غير ناجح ❌، راجع الشرح المفصل تحت وركز على الفخاخ.")));
    } else {
      c.appendChild(el("p", "score-big", correct + " / " + quiz.qs.length));
      c.appendChild(el("p", null, "صحيح: " + correct + " — خاطئ: " + wrong + " — دون جواب: " + blank));
    }
    var again = el("button", "btn", MODE_PAGE === "bar" ? "محاكاة جديدة" : "رجوع للأقسام"); again.type = "button";
    again.addEventListener("click", MODE_PAGE === "bar" ? renderBarIntro : renderSections);
    c.appendChild(again);
    app.appendChild(c);

    var rev = el("div", "card");
    rev.appendChild(el("h2", null, "مراجعة مفصلة — الشرح الكامل لكل سؤال"));
    quiz.qs.forEach(function (q, i) {
      var item = el("div", "card");
      var head = el("p");
      head.appendChild(el("span", "badge", "سؤال " + (i + 1)));
      head.appendChild(el("span", "badge", q.article));
      var state = quiz.answers[i] < 0 ? "دون جواب (0)" : quiz.answers[i] === q.answer_index ? "صحيح (+1)" : "خاطئ (−1)";
      head.appendChild(el("span", "badge hard", state));
      item.appendChild(head);
      item.appendChild(el("p", "q-text", q.question));
      var ul = el("ul");
      q.options.forEach(function (opt, j) {
        var mark = j === q.answer_index ? "✅ " : (quiz.answers[i] === j ? "❌ " : "");
        ul.appendChild(el("li", null, mark + LETTERS[j] + ". " + opt));
      });
      item.appendChild(ul);
      item.appendChild(explanationBox(q));
      rev.appendChild(item);
    });
    app.appendChild(rev);
    window.scrollTo(0, 0);
  }
})();
