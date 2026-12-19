// Strings and helpers shared by index.html (public form) and expert.html. Load after i18n.js.
Object.assign(AR, {
  pub_title: "توسيم الأخبار", pub_intro: "اقرأ الخبر ثم أجب عن الأسئلة. تُحفظ إجاباتك وتُرسَل تلقائياً، ويمكنك التوقف والعودة لاحقاً من نفس المتصفح.",
  pub_guide: "كيف أجيب؟ (الإرشادات الكاملة)", pub_prev: "السابق", pub_save: "حفظ والتالي",
  pub_q0: "هل موضوع الخبر الرئيسي هو الصراع الفلسطيني الإسرائيلي؟", pub_q0h: "يشمل غزة والضفة الغربية والقدس وإسرائيل والأسرى والرهائن. اختر «ذو صلة جزئياً» إذا كان جزء منه فقط عن الصراع، وأجب عندها عن ذلك الجزء فقط.", pub_q1: "إن كان مضمون الخبر صحيحاً، مصلحة أي جانب يخدم؟",
  pub_q2: "هل أسلوب الكتابة متعاطف مع أحد الجانبين؟", pub_q2h: "احكم على صوت الكاتب فقط: العنوان والسرد واختيار الكلمات. الكلام داخل الاقتباسات يعود لقائله. واقعة تخدم جانباً تُروى بلغة محايدة = «محايد».",
  pub_q1h: "افترض أن كل ما ورد في الخبر صحيح. احكم على الوقائع، لا على الصياغة.", pub_conf: "مدى ثقتك (اختياري):",
  pub_need: "اختر إجابة لكل سؤال.", pub_sent: "✓ تم الحفظ والإرسال", pub_pending: "محفوظ، وسيُرسل عند توفر الاتصال",
  pub_done: "شكراً لك!", pub_done2: "أجبت عن كل الأخبار. يمكنك الرجوع لتعديل أي إجابة.", pub_back: "مراجعة الإجابات",
});
Object.assign(EN, {
  pub_title: "News labeling", pub_intro: "Read the article, then answer the questions. Answers are saved and sent automatically; you can stop and come back later in the same browser.",
  pub_guide: "How do I answer? (full guidelines)", pub_prev: "Previous", pub_save: "Save and next",
  pub_q0: "Is the article mainly about the Palestinian–Israeli conflict?", pub_q0h: "Includes Gaza, the West Bank, Jerusalem, Israel, hostages and prisoners. Choose partly relevant if only one section is about it, and answer for that section only.", pub_q1: "If the content is true, whose interest does it serve?",
  pub_q2: "Is the writing sympathetic to one side?", pub_q2h: "Judge only the author's own voice: headline, narration, word choice. Words inside quotations belong to the speaker. A fact that helps one side, told in plain language, is neutral.",
  pub_q1h: "Assume every reported fact is true. Judge the facts, not the wording.", pub_conf: "How sure are you (optional):",
  pub_need: "Choose an answer for every question.", pub_sent: "✓ Saved and sent", pub_pending: "Saved; will be sent when online",
  pub_done: "Thank you!", pub_done2: "You answered every article. You can go back to change any answer.", pub_back: "Review answers",
});
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const NEEDS = ["relevant", "partly_relevant"];
// votes (expert page only): {human: {label: count}, model: {label: count}}, shown as badges on each option
const opts = (name, list, val, cls = "", votes = null) => `<div class="opts ${cls}">${list.map(o => {
  const by = votes ? ["human", "model"].filter(w => votes[w][o]).map(w => `<b class="${w}">${t("pub_" + w)} ×${votes[w][o]}</b>`).join("") : "";
  return `<label class="${by ? "voted" : ""}"><input type="radio" name="${name}" value="${o}" ${val === o ? "checked" : ""}><span>${esc(LANG === "ar" ? tl(o) : o.replace(/_/g, " "))}${by && `<em class="by">${by}</em>`}</span></label>`;
}).join("")}</div>`;
