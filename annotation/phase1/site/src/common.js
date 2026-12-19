// Shared helpers for the Display pages (not used by /label).
const MODELS = ["luna", "gemini", "deepseek", "haiku"];
const MNAME = {luna: "GPT-6 Luna", gemini: "Gemini 3.8 Flash", deepseek: "DeepSeek V4.1 Flash", haiku: "Claude Haiku 5.5"};
const COLOR = {luna: "#2a78d6", gemini: "#eb6834", deepseek: "#1baf7a", haiku: "#eda100"};
const QS = ["q0_relevance", "q1_interest", "q2_framing"];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const getJSON = p => fetch(p).then(r => r.json());

function nav(on) {
  const links = [["dashboard.html", "Dashboard"], ["index.html", "Report"], ["items.html", "Items"], ["summary.html", "Summaries"], ["prompt.html", "Prompt"], ["answers.html", "Form answers"], ["admin.html", "Admin"]];
  document.querySelector("header").innerHTML = `<b>${t("BZU Phase 1 annotation")}</b>` +
    links.map(([h, x]) => `<a href="${h}" class="${h === on ? "on" : ""}">${t(x)}</a>`).join("") + `<span style="margin-inline-start:auto"><a href="#" id="signout" style="margin-inline-end:14px">${t("Sign out")}</a> ${langSwitch()}</span>`;
  document.getElementById("signout").onclick = e => { e.preventDefault(); fetch("/api/auth/sign-out", {method: "POST", headers: {"content-type": "application/json"}, body: "{}"}).finally(() => location.href = "login.html"); };
}

function legend(models = MODELS) {
  return `<div class="legend">${models.map(m => `<span><span class="sw" style="background:${COLOR[m]}"></span> ${MNAME[m]}</span>`).join("")}</div>`;
}

// Grouped bar chart: cats on x, one bar per series. data[series][cat] = value. Native <title> tooltips.
function groupedBars(cats, series, data, {h = 190, fmt = v => v, color = s => COLOR[s] || "#2a78d6"} = {}) {
  const W = Math.max(420, cats.length * (series.length * 16 + 34)), pad = 28, base = h - 34;
  const max = Math.max(1, ...series.flatMap(s => cats.map(c => data[s][c] || 0)));
  const gw = (W - pad) / cats.length, bw = Math.min(14, (gw - 12) / series.length);
  let g = `<line x1="${pad}" x2="${W}" y1="${base}" y2="${base}" stroke="#c9c8c3"/>`;
  cats.forEach((c, i) => {
    const x0 = pad + i * gw + (gw - bw * series.length - 2 * (series.length - 1)) / 2;
    series.forEach((s, j) => {
      const v = data[s][c] || 0, bh = (base - 12) * v / max, x = x0 + j * (bw + 2);
      if (bh >= 1) g += `<path d="M${x},${base}V${base - bh + Math.min(4, bh)}q0,${-Math.min(4, bh)} 4,${-Math.min(4, bh)}h${bw - 8}q4,0 4,${Math.min(4, bh)}V${base}Z" fill="${color(s)}"><title>${esc(tl(MNAME[s] || s))} · ${esc(tl(c))}: ${fmt(v)}</title></path>`;
      g += `<rect x="${x - 1}" y="8" width="${bw + 2}" height="${base - 8}" fill="transparent"><title>${esc(tl(MNAME[s] || s))} · ${esc(tl(c))}: ${fmt(v)}</title></rect>`;
    });
    g += `<text x="${pad + i * gw + gw / 2}" y="${base + 14}" text-anchor="middle">${esc(ts(c))}</text>`;
  });
  g += `<text x="${pad - 4}" y="14" text-anchor="end">${fmt(max)}</text><text x="${pad - 4}" y="${base}" text-anchor="end">0</text>`;
  return `<svg class="chart" dir="ltr" viewBox="0 0 ${W} ${h}" width="100%" style="max-width:${W}px" role="img">${g}</svg>`;
}

function table(head, rows) {
  return `<div class="tw"><table><tr>${head.map(h => `<th>${esc(t(h))}</th>`).join("")}</tr>${rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</table></div>`;
}

const label = (it, m, q) => it.models[m].missing ? "MISSING" : (it.models[m][q] ?? "NA");
