// Sign in / sign up / new password, shared by the expert page and the dashboard. Load after i18n.js and the page's helpers (esc).
Object.assign(AR, {
  acc_in: "تسجيل الدخول", acc_up: "إنشاء حساب", acc_name: "الاسم الكامل", acc_email: "البريد الإلكتروني", acc_pw: "كلمة المرور",
  acc_newpw: "كلمة المرور الجديدة (٨ أحرف على الأقل)", acc_set: "حفظ كلمة المرور", acc_google: "المتابعة بحساب Google", acc_or: "أو",
  acc_to_up: "ليس لديك حساب؟ أنشئ حساباً", acc_to_in: "لديك حساب؟ سجّل الدخول", acc_out: "تسجيل الخروج", acc_again: "تحقّق مرة أخرى",
  acc_forgot: "نسيت كلمة المرور؟ اطلب من المشرف رابطاً لتعيين كلمة جديدة.", acc_no: "هذا الحساب لا يملك صلاحية فتح هذه الصفحة.", acc_ask: "اطلب الصلاحية من المشرف.",
  acc_changed: "تم حفظ كلمة المرور. سجّل الدخول الآن.", acc_net: "تعذّر الاتصال بخدمة الحسابات. حاول بعد قليل.",
  INVALID_EMAIL_OR_PASSWORD: "البريد الإلكتروني أو كلمة المرور غير صحيحة.", USER_EXISTS: "يوجد حساب بهذا البريد. سجّل الدخول بالطريقة التي استخدمتها أول مرة.",
  INVALID_TOKEN: "الرابط منتهي أو مستخدم. اطلب رابطاً جديداً من المشرف.", TOO_MANY: "محاولات كثيرة. انتظر قليلاً ثم حاول.", acc_bad: "تعذّر إتمام الطلب. تحقّق من البيانات.",
});
Object.assign(EN, {
  acc_in: "Sign in", acc_up: "Create account", acc_name: "Full name", acc_email: "Email", acc_pw: "Password",
  acc_newpw: "New password (at least 8 characters)", acc_set: "Save password", acc_google: "Continue with Google", acc_or: "or",
  acc_to_up: "No account? Create one", acc_to_in: "Have an account? Sign in", acc_out: "Sign out", acc_again: "Check again",
  acc_forgot: "Forgot your password? Ask the admin for a reset link.", acc_no: "This account cannot open this page.", acc_ask: "Ask the admin for access.",
  acc_changed: "Password saved. Sign in now.", acc_net: "Could not reach the accounts service. Try again shortly.",
  INVALID_EMAIL_OR_PASSWORD: "Wrong email or password.", USER_EXISTS: "An account with this email exists. Sign in the way you did the first time.",
  INVALID_TOKEN: "This link has expired or was used. Ask the admin for a new one.", TOO_MANY: "Too many tries. Wait a little and try again.", acc_bad: "That did not work. Check what you typed.",
});

const authPost = (path, body = {}) => fetch("/api/auth/" + path, {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(body)});
const signOut = () => authPost("sign-out").finally(() => location.reload());

// Shows the right form in el until someone with one of the roles is signed in, then calls ready(user).
async function accountGate(el, roles, ready) {
  const P = new URLSearchParams(location.search), token = P.get("reset"), oauthError = P.get("error");
  if (token || oauthError) { // keep the token and error out of the address bar and history
    P.delete("reset"); P.delete("error"); P.delete("error_description");
    history.replaceState(null, "", location.pathname + (P.size ? "?" + P : ""));
  }
  let google = false;
  const say = (text, bad = true) => { const m = el.querySelector(".msg"); m.textContent = text; m.classList.toggle("bad", bad); };

  async function check() {
    el.hidden = false;
    try {
      const [s, c] = await Promise.all(["/api/auth/get-session", "/api/accounts/config"].map(u => fetch(u).then(r => { if (!r.ok) throw 0; return r.json(); })));
      google = c.google;
      if (!s) return form("in");
      if (roles.includes(s.user.role)) { el.hidden = true; el.innerHTML = ""; return ready(s.user); }
      el.innerHTML = `<div class="login"><h2>${t("acc_no")}</h2><p>${t("acc_ask")}</p><p dir="ltr">${esc(s.user.email)}</p>
        <button class="primary" id="again">${t("acc_again")}</button><button class="link" id="leave">${t("acc_out")}</button></div>`;
      el.querySelector("#again").onclick = check; el.querySelector("#leave").onclick = signOut;
    } catch (e) {
      el.innerHTML = `<div class="login"><p class="msg bad" role="alert">${t("acc_net")}</p><button class="primary">${t("acc_again")}</button></div>`;
      el.querySelector("button").onclick = check;
    }
  }

  function form(mode) {
    const field = (name, label, type, auto, extra = "") => `<label>${t(label)}<input name="${name}" type="${type}" autocomplete="${auto}" required ${extra}></label>`;
    el.innerHTML = `<form class="login"><h2>${t({in: "acc_in", up: "acc_up", reset: "acc_newpw"}[mode])}</h2><p class="msg" role="alert"></p>
      ${mode === "up" ? field("name", "acc_name", "text", "name", 'maxlength="100"') : ""}
      ${mode !== "reset" ? field("email", "acc_email", "email", "username", 'dir="ltr"') : ""}
      ${field("password", mode === "in" ? "acc_pw" : "acc_newpw", "password", mode === "in" ? "current-password" : "new-password", `dir="ltr" ${mode === "in" ? "" : 'minlength="8"'} maxlength="128"`)}
      <button class="primary">${t({in: "acc_in", up: "acc_up", reset: "acc_set"}[mode])}</button>
      ${google && mode !== "reset" ? `<p class="or">${t("acc_or")}</p><button type="button" id="google">${t("acc_google")}</button>` : ""}
      ${mode !== "reset" ? `<button type="button" class="link" id="other">${t(mode === "in" ? "acc_to_up" : "acc_to_in")}</button>` : ""}
      ${mode === "in" ? `<p class="note">${t("acc_forgot")}</p>` : ""}</form>`;
    const f = el.querySelector("form"), busy = on => f.querySelectorAll("button").forEach(b => b.disabled = on);
    const send = async (path, body, done) => {
      busy(true); say("");
      try {
        const r = await authPost(path, body), d = await r.json().catch(() => ({}));
        if (r.ok) return await done(d);
        const code = r.status === 429 ? "TOO_MANY" : /^USER_ALREADY_EXISTS/.test(d.code) ? "USER_EXISTS" : d.code;
        say(r.status >= 500 ? t("acc_net") : AR[code] ? t(code) : t("acc_bad"));
      } catch (e) { say(t("acc_net")); }
      busy(false);
    };
    f.onsubmit = e => {
      e.preventDefault();
      const v = Object.fromEntries(new FormData(f));
      if (mode === "in") send("sign-in/email", v, check);
      if (mode === "up") send("sign-up/email", v, check);
      if (mode === "reset") send("reset-password", {newPassword: v.password, token}, async () => { await check(); if (el.querySelector("form")) say(t("acc_changed"), false); });
    };
    const other = f.querySelector("#other"), g = f.querySelector("#google"), here = location.pathname + location.search;
    if (other) other.onclick = () => form(mode === "in" ? "up" : "in");
    if (g) g.onclick = () => send("sign-in/social", {provider: "google", callbackURL: here, errorCallbackURL: here}, d => { location.href = d.url; });
  }

  if (token) { el.hidden = false; return form("reset"); }
  await check();
  if (oauthError && el.querySelector(".msg")) say(t(oauthError === "account_not_linked" ? "USER_EXISTS" : "acc_bad"));
}
