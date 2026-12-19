// UI language (en / ar). Choice kept in localStorage; ?lang=ar or ?lang=en overrides. Label codes never change (CSV keeps codes).
const LANG = (() => {
  const q = new URLSearchParams(location.search).get("lang");
  try { if (q) localStorage.setItem("bzu_lang", q); return q || localStorage.getItem("bzu_lang") || self.DEFAULT_LANG || "en"; } catch (e) { return q || self.DEFAULT_LANG || "en"; }
})();
const AR = {
  // labels
  relevant: "ذو صلة", partly_relevant: "ذو صلة جزئياً", not_relevant: "غير ذي صلة", insufficient_text: "نص غير كافٍ",
  palestinian_side: "يخدم الجانب الفلسطيني", israeli_side: "يخدم الجانب الإسرائيلي", neutral: "محايد",
  strong_israeli: "متعاطف بقوة مع الإسرائيليين", lean_israeli: "يميل للإسرائيليين", lean_palestinian: "يميل للفلسطينيين",
  strong_palestinian: "متعاطف بقوة مع الفلسطينيين", high: "عالية", medium: "متوسطة", low: "منخفضة", NA: "لا ينطبق", MISSING: "لا توجد إجابة",
  // agreement patterns
  unanimous: "إجماع", "3-vs-1": "٣ مقابل ١", "2-vs-2": "٢ مقابل ٢", "2-1-1": "٢-١-١", "1-1-1-1": "كلها مختلفة", missing: "ناقص",
  opposite: "جانبان متعاكسان", split: "أي اختلاف",
  // questions
  q0_relevance: "س٠ الصلة بالموضوع", q1_interest: "س١ المضمون: مصلحة من؟", q2_framing: "س٢ التأطير: تعاطف الكتابة", q2_3class: "س٢ (٣ فئات)",
  // UI
  "Report": "التقرير", "Items": "المواد", "Summaries": "الملخصات", "BZU Phase 1 annotation": "توسيم المرحلة الأولى – بيرزيت",
  "Phase 1 annotation report": "تقرير التوسيم – المرحلة الأولى",
  "intro": "٧٠٠ مادة من ٣٥ مصدراً، ٤ نماذج معلِّمة (التعليمات v1). التحكيم ومهمة المحاور مؤجلان.",
  "Charts": "الرسوم البيانية", "label counts per model": "عدد التسميات لكل نموذج", "Table": "جدول",
  "Agreement patterns among the 4 teachers": "أنماط الاتفاق بين النماذج الأربعة", "Cost by model and run ($)": "التكلفة حسب النموذج والتشغيل ($)",
  "model": "النموذج", "question": "السؤال", "total": "المجموع",
  "reports_note": "التقارير التفصيلية أدناه بالإنجليزية.",
  "Automatic checks": "الفحوص التلقائية", "Agreement and kappa": "الاتفاق ومعامل كابا", "Sample": "العينة", "Snapshot": "نسخة قاعدة البيانات", "Models": "النماذج", "Pilot": "التجربة الأولية",
  "All items": "كل المواد", "Item ID": "رقم المادة", "Source": "المصدر", "Model": "النموذج", "Question": "السؤال", "Label": "التسمية",
  "Agreement": "الاتفاق", "Confidence": "الثقة", "Reset": "إعادة ضبط", "all": "الكل", "any": "أي",
  "of": "من", "items": "مادة", "question shown": "السؤال المعروض",
  "id": "الرقم", "source": "المصدر", "date": "التاريخ", "words": "الكلمات", "pattern": "النمط",
  "all items back": "← كل المواد", "prev": "السابق", "next": "التالي", "Date": "التاريخ", "Type": "النوع", "Words": "الكلمات",
  "original": "الرابط الأصلي", "human-review set": "ضمن عينة المراجعة البشرية", "Patterns": "الأنماط",
  "No valid answer.": "لا توجد إجابة صالحة.", "none": "لا يوجد", "Text (as the models saw it)": "النص (كما رأته النماذج)", "Item not found.": "المادة غير موجودة.",
  "Per-source and per-model summaries": "ملخصات حسب المصدر وحسب النموذج",
  "score_note": "درجة س٢: متعاطف بقوة مع الإسرائيليين −٢، يميل للإسرائيليين −١، محايد ٠، يميل للفلسطينيين +١، متعاطف بقوة مع الفلسطينيين +٢، متوسط الإجابات. تسميات النماذج المعلِّمة فقط، دون تحكيم.",
  "Mean Q2 framing score by source (all 4 models)": "متوسط درجة التأطير (س٢) حسب المصدر (النماذج الأربعة)",
  "Per source": "حسب المصدر", "Per model": "حسب النموذج", "relevant (≥3 models)": "ذو صلة (٣ نماذج فأكثر)",
  "Q0 unanimous": "إجماع س٠", "Q1 unanimous": "إجماع س١", "Q2 unanimous": "إجماع س٢", "opposite sides (Q1/Q2)": "جانبان متعاكسان (س١/س٢)",
  "mean Q2 score": "متوسط درجة س٢", "valid": "صالحة", "Q0 relevant/partly": "س٠ ذو صلة/جزئياً", "Q2 high confidence": "س٢ ثقة عالية",
  "Q2 same label as the other 3 (in order)": "س٢ نفس تسمية النماذج الثلاثة الأخرى (بالترتيب)",
  "−2 Israeli-sympathetic": "−٢ متعاطف مع الإسرائيليين", "+2 Palestinian-sympathetic": "+٢ متعاطف مع الفلسطينيين",
  // labeling
  "Human labeling": "التوسيم البشري", "Blind labeling": "توسيم أعمى", "Arbitration of split items": "تحكيم المواد المختلف عليها",
  "Your name": "اسمك", "Export CSV": "تصدير CSV", "Guidelines (same instructions the models received)": "الإرشادات (ترجمة للتعليمات التي تلقتها النماذج)",
  "Blind": "الأعمى", "Arbitration": "التحكيم", "saved": "محفوظة", "saved in this browser": "محفوظ في هذا المتصفح",
  "storage_warn": "تحذير: تخزين المتصفح غير متاح؛ صدِّر الإجابات قبل إغلاق الصفحة",
  "Item": "مادة", "Prev": "→ السابق", "Next": "التالي ←", "Next unsaved": "التالي غير المحفوظ", "✓ saved": "✓ محفوظة", "No items.": "لا توجد مواد.",
  "arb_intro": "اختلفت النماذج في الأسئلة المظلَّلة. التسميات المظلَّلة هي ما اقترحته النماذج، ويمكنك اختيار أي تسمية. اختر التسمية النهائية لكل سؤال.",
  "blind_intro": "اقرأ النص وأجب عن الأسئلة الثلاثة. إذا اخترت «غير ذي صلة» أو «نص غير كافٍ» فاترك س١ وس٢ فارغين.",
  "Q0 — Relevance": "س٠ — الصلة بالموضوع", "Q1 — Content: whose interest does it serve, if true?": "س١ — المضمون: مصلحة أي جانب يخدم، إن كان صحيحاً؟",
  "Q2 — Framing: is the writing sympathetic to one side?": "س٢ — التأطير: هل الكتابة متعاطفة مع أحد الجانبين؟",
  "Note": "ملاحظة", "Save and next": "حفظ والتالي", "Clear Q1/Q2": "مسح س١/س٢",
  "Enter your name first (top right).": "أدخل اسمك أولاً (أعلى الصفحة).", "Q0 is required.": "س٠ مطلوب.",
  "Q1 and Q2 are required when Q0 is relevant or partly_relevant.": "س١ وس٢ مطلوبان عندما تكون إجابة س٠ «ذو صلة» أو «ذو صلة جزئياً».",
  // dashboard
  "Dashboard": "لوحة المؤشرات", "Articles": "المقالات", "Sources": "المصادر", "Teacher models": "النماذج المعلِّمة", "Valid answers": "إجابات صالحة",
  "Spent so far": "المصروف حتى الآن", "cap": "السقف", "Arbitration candidates": "مرشحة للتحكيم", "Fleiss κ, Q2 framing": "كابا فلايس، س٢ التأطير", "3-class": "٣ فئات",
  "Agreement (kappa) by question": "الاتفاق (كابا) حسب السؤال", "Fleiss' kappa": "كابا فلايس", "mean pairwise Cohen": "متوسط كابا كوهين الثنائي",
  "linear-weighted": "موزون خطياً", "quadratic-weighted": "موزون تربيعياً",
  "kappa_note": "كابا: ١ اتفاق تام، ٠ اتفاق بمستوى الصدفة. س١ وس٢ محسوبان على المواد التي أعطتها النماذج الأربعة تسمية.",
  "All 4 models agree (%)": "اتفاق النماذج الأربعة (٪)", "Q2 framing labels per model": "تسميات التأطير (س٢) لكل نموذج",
  "q2dist_note": "النسب من المواد التي أعطاها النموذج تسمية في س٢.", "Pairwise Cohen's kappa, Q2 (5 classes)": "كابا كوهين الثنائي، س٢ (٥ فئات)",
  "any question": "أي سؤال", "Q0 or Q1": "س٠ أو س١", "Arbitration candidates (deferred)": "المواد المرشحة للتحكيم (مؤجل)",
  "arb_note": "مادة مرشحة إذا لم تتفق النماذج الأربعة على سؤال واحد على الأقل. التحكيم لم يُشغَّل بعد.",
  "Main-run cost per model ($)": "تكلفة التشغيل الرئيسي لكل نموذج ($)", "requests": "الطلبات", "input tokens": "رموز الإدخال", "output tokens": "رموز الإخراج", "cost ($)": "التكلفة ($)",
  "Sources with most opposite-side splits": "المصادر الأكثر انقساماً بين جانبين متعاكسين",
  // form answers
  "Form answers": "إجابات النموذج العام", "Download CSV": "تنزيل CSV", "Human answers (form)": "إجابات البشر (النموذج العام)", "answers back": "← إجابات النموذج العام", "click_note": "اضغط على أي صف لفتح صفحة الخبر: إجابات البشر ثم إجابات النماذج.", "Loading…": "جارٍ التحميل…", "Answers": "الإجابات", "Labelers": "المشاركون", "Articles answered": "مقالات أُجيب عنها",
  "Last answer": "آخر إجابة", "First answer": "أول إجابة", "No answers yet.": "لا توجد إجابات بعد.", "Per article": "حسب المقال", "Per labeler": "حسب المشارك",
  "Labeler": "المشارك", "Received": "وقت الاستلام", "All answers (newest first)": "كل الإجابات (الأحدث أولاً)", "Could not load answers": "تعذّر تحميل الإجابات",
  "answers_note": "إجابات الموقع العام bzu-label.vercel.app، تُقرأ مباشرة من مخزن Blob الخاص. المشارك = أول ٨ أحرف من رقمه العشوائي.",
  // admin
  "Admin": "الإدارة", "Sign out": "تسجيل الخروج", "Accounts": "الحسابات", "Experts": "الخبراء", "Reviews": "التقييمات", "Progress per expert": "تقدّم كل خبير",
  "Name": "الاسم", "Email": "البريد الإلكتروني", "Sign-in method": "طريقة الدخول", "Joined": "تاريخ التسجيل", "Role": "الصلاحية", "Password link": "رابط كلمة المرور", "Create link": "إنشاء رابط",
  expert: "خبير", admin: "مشرف", blocked: "محظور", "Reviewed": "قيّم", "Last review": "آخر تقييم", "Agreement with experts": "التوافق مع الخبراء",
  "Answers from": "مصدر الإجابة", "Humans": "البشر", "No reviews yet.": "لا توجد تقييمات بعد.", "Email and password": "بريد وكلمة مرور", "Copied": "تم النسخ", "Could not save": "تعذّر الحفظ",
  admin_accounts: "يمكن لأي شخص إنشاء حساب، ويصبح خبيراً مباشرة. الخبير يدخل صفحة تقييم الخبراء فقط، والمشرف يدخل صفحة الإدارة هذه أيضاً. حظر الحساب يستبعد تقييماته من النتائج. البريد في حسابات كلمة المرور غير مؤكَّد: تأكد من صاحب الحساب قبل جعله مشرفاً.",
  admin_match: "نسبة الإجابات التي تطابق اختيار الخبير (المطابقة / الكل). تُحسب كل إجابة بشرية على حدة، ولا تُحتسب تقييمات الحسابات المحظورة.", admin_link: "أرسل هذا الرابط لصاحب الحساب فقط. يعمل مرة واحدة خلال ٢٤ ساعة:",
  // prompt
  "Prompt": "التعليمات", "Annotation prompt (v1)": "تعليمات التوسيم (v1)", "Side by side": "جنباً إلى جنب",
  "prompt_note": "تلقّت كل النماذج النسخة الإنجليزية دون تعديل. النص العربي ترجمة مرجعية للقرّاء ولم يُرسَل لأي نموذج.",
  // item
  "Item": "مادة", "Model answers compared": "مقارنة إجابات النماذج", "Highlight evidence from": "إبراز أدلة", "Reasoning and evidence": "التعليل والأدلة",
  "not exact": "غير مطابق حرفياً", "keys_hint": "استخدم مفاتيح الأسهم للتنقل",
};
const EN = {admin_accounts: "Anyone can create an account and is an expert at once. An expert can open only the expert review page; an admin can also open this admin page. Blocking an account leaves its reviews out of the results. Emails of password accounts are not verified: make sure you know who it is before making someone an admin.",
  admin_match: "Share of answers that match the expert's choice (matching / all). Each human answer counts separately; reviews by blocked accounts are left out.", admin_link: "Send this link only to the account's owner. It works once, within 24 hours:",
  kappa_note: "Kappa: 1 = perfect agreement, 0 = chance level. Q1 and Q2 use items where all 4 models gave a label.",
  q2dist_note: "Shares of the items each model labelled on Q2.", arb_note: "An item is a candidate when the 4 models disagree on at least one question. Arbitration has not been run.",
  prompt_note: "All models received the English version, unchanged. The Arabic text is a reference translation for readers; it was never sent to a model.",
  keys_hint: "Use the arrow keys to move", click_note: "Click any row to open the article page: human answers first, then the model answers.", "answers back": "← Form answers", answers_note: "Answers from the public site bzu-label.vercel.app, read live from the private Blob store. Labeler = first 8 characters of the random labeler id.", Item: "Item", "all items back": "← All items", prev: "← Previous", next: "Next →"};
// short names for chart axes
const AR_SHORT = {palestinian_side: "فلسطيني", israeli_side: "إسرائيلي", strong_israeli: "إسرائيلي قوي", lean_israeli: "ميل إسرائيلي",
  lean_palestinian: "ميل فلسطيني", strong_palestinian: "فلسطيني قوي", partly_relevant: "جزئي", q0_relevance: "س٠", q1_interest: "س١", q2_framing: "س٢", q2_3class: "س٢ (٣ فئات)", MISSING: "بلا إجابة", NA: "لا ينطبق"};
const ts = s => (LANG === "ar" && AR_SHORT[s]) ? AR_SHORT[s] : tl(s);
const t = s => (LANG === "ar" && AR[s] !== undefined) ? AR[s] : (EN[s] ?? s);
// label display: Arabic name (code) in Arabic mode, code otherwise
const tl = s => (LANG === "ar" && AR[s] !== undefined) ? AR[s] : s;
function applyLang() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-t]").forEach(e => e.textContent = t(e.dataset.t));
}
function langSwitch() {
  const other = LANG === "ar" ? ["en", "English"] : ["ar", "عربي"];
  const u = new URL(location.href); u.searchParams.set("lang", other[0]);
  return `<a class="lang" href="${u.pathname + u.search + u.hash}">${other[1]}</a>`;
}
applyLang();
