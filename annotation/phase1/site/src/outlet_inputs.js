(() => {
  const text = (en, ar) => LANG === "ar" ? ar : en;
  const byId = id => document.getElementById(id);
  const select = byId("outlet-inputs-select");
  const status = byId("outlet-inputs-status");
  const record = byId("outlet-inputs-record");
  const events = {
    oct7: text("October 7 and escalation", "7 أكتوبر والتصعيد"),
    jabalia_oct9: text("Jabalia on October 9", "جباليا في 9 أكتوبر"),
    al_ahli: text("Al-Ahli Hospital", "المستشفى الأهلي"),
    jabalia: text("Late-October Jabalia strikes", "غارات جباليا أواخر أكتوبر"),
    rafah: text("Rafah crossing", "معبر رفح")
  };
  const kinds = {
    organization: text("Organization", "المؤسسة"),
    policy: text("Editorial policy", "السياسة التحريرية"),
    reference: text("Cross-check", "مرجع للتحقق")
  };

  byId("outlet-inputs-link").textContent = text("See the input data", "عرض البيانات المستخدمة");
  byId("outlet-inputs-title").textContent =
    text("Input data used for outlet evaluation", "البيانات المستخدمة لتقييم القنوات");
  byId("outlet-inputs-label").textContent = text("Choose an outlet", "اختر وسيلة إعلامية");
  byId("outlet-register-link").textContent = text("Outlet register", "سجل القنوات");
  byId("outlet-packets-link").textContent = text("Full evidence packets", "حزم الأدلة الكاملة");
  status.textContent = text("Loading input data…", "جارٍ تحميل البيانات…");

  function element(tag, value, className) {
    const node = document.createElement(tag);
    if (value) node.textContent = value;
    if (className) node.className = className;
    return node;
  }

  function sourceLink(url, label) {
    try {
      const source = new URL(url);
      if (!["https:", "http:"].includes(source.protocol)) return null;
      const link = element("a", label);
      link.href = source.href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      return link;
    } catch {
      return null;
    }
  }

  function evidenceEntry(item) {
    const entry = element("details", "", "q");
    const title = element("bdi", item.title);
    const summary = element("summary");
    summary.append(title);
    entry.append(summary);
    const meta = [item.id, kinds[item.kind], events[item.event], item.date, item.agency_credit]
      .filter(Boolean).join(" · ");
    const detail = element("p", meta, "small muted");
    detail.dir = "auto";
    entry.append(detail);

    if (item.provenance) {
      const format = item.provenance.includes("excerpt")
        ? text("Opening excerpt used in the evaluation", "مقتطف افتتاحي استُخدم في التقييم")
        : text("Publisher-based evidence summary", "ملخص للأدلة من صفحة الناشر");
      entry.append(element("p", format, "small muted"));
    }

    if (item.text) {
      const excerpt = element("p", item.text);
      excerpt.dir = "auto";
      entry.append(excerpt);
    }

    const primary = sourceLink(item.url, text("Open source", "افتح المصدر"));
    const extra = sourceLink(item.additional_url, text("Additional source", "مصدر إضافي"));
    if (primary) entry.append(primary);
    if (extra) {
      if (primary) entry.append(" · ");
      entry.append(extra);
    }
    return entry;
  }

  function render(outlet) {
    const profile = element("div", "", "card");
    const name = element("h3", outlet.outlet);
    name.dir = "auto";
    profile.append(name);
    const languages = {ar: text("Arabic", "العربية"), en: text("English", "الإنجليزية")};
    const fields = [
      [text("Country or base", "البلد أو المقر"), outlet.country_or_base],
      [text("Ownership or operator", "الملكية أو الجهة المشغلة"), outlet.operator_or_owner],
      [text("Funding", "التمويل"), outlet.funding],
      [text("Edition language", "لغة النسخة"), languages[outlet.edition
