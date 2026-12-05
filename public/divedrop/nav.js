// Shared top bar for every DiveDrop page, plus the styles of the shared footer. Each page loads
// this right before <main>, so the bar is in place before first paint. Every page exists in three
// languages at its own address (/, /fr/, /nl/), written out by tools/divedrop_pages.py; this
// script adopts the page's language links and sends a visitor to the language they chose before.
(function () {
  const L = {
    en: { compatibility: "Compatibility", changelog: "What's new", support: "Support", press: "Press", download: "Download", menu: "Menu" },
    fr: { compatibility: "Compatibilité", changelog: "Nouveautés", support: "Support", press: "Presse", download: "Télécharger", menu: "Menu" },
    nl: { compatibility: "Compatibiliteit", changelog: "Wat is er nieuw", support: "Support", press: "Pers", download: "Downloaden", menu: "Menu" }
  };
  const ITEMS = ["compatibility", "changelog", "support"];  // Press stays in the footers only.

  // Works on divedrop.app (pages at the root) and on the repo layout (/divedrop/...).
  const path = location.pathname;
  const m = path.match(/^(.*?\/divedrop\/)/);
  const root = m ? m[1] : "/";
  const segs = path.slice(root.length).split("/");
  const pathLang = segs[0] === "fr" || segs[0] === "nl" ? segs.shift() : null;
  const pageLang = (document.documentElement.lang || "en").slice(0, 2);
  const toggle = document.querySelector("body > .lang-toggle");
  let stored = null;
  try { stored = localStorage.getItem("divedrop.lang"); } catch (e) {}

  // A page in three languages carries links to the other two. Send the visitor to the language they
  // picked before or, on an English page, to their browser's language. Crawlers keep the page they asked for.
  if (toggle) {
    const browser = (l => l.startsWith("nl") ? "nl" : l.startsWith("fr") ? "fr" : "en")((navigator.language || "").toLowerCase());
    const want = stored || (pageLang === "en" ? browser : pageLang);
    const other = want !== pageLang && toggle.querySelector('a[hreflang="' + want + '"]');
    if (other) { location.replace(other.href + location.search + location.hash); return; }
    toggle.querySelectorAll("a[hreflang]").forEach(a => a.addEventListener("click", () => {
      try { localStorage.setItem("divedrop.lang", a.hreflang); } catch (e) {}
    }));
  }
  const lang = toggle ? pageLang : (pathLang || (L[stored] ? stored : "en"));
  const base = root + (lang === "en" ? "" : lang + "/");
  const current = segs[0];
  const home = current === "" || current === "index.html";

  const css = `
  .ddnav{position:sticky;top:0;z-index:50;background:rgba(249,249,251,.84);-webkit-backdrop-filter:saturate(1.4) blur(14px);backdrop-filter:saturate(1.4) blur(14px);border-bottom:1px solid transparent;transition:border-color .2s}
  .ddnav.scrolled{border-bottom-color:rgba(17,24,39,.08)}
  .ddnav-in{max-width:1000px;margin:0 auto;padding:.65rem 1.25rem;display:flex;align-items:center;gap:1rem}
  .ddnav-brand{display:flex;align-items:center;gap:.55rem;margin-right:auto;text-decoration:none;color:#111827;font-weight:700;font-size:1.05rem;letter-spacing:-.01em}
  .ddnav-brand img{width:30px;height:30px;border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.14)}
  .ddnav-links{display:flex;gap:.15rem}
  .ddnav-links a,.ddnav-panel a.lnk{color:#4b5563;text-decoration:none;font-weight:500;font-size:.93rem;padding:.45rem .7rem;border-radius:10px;transition:background .15s,color .15s}
  .ddnav-links a:hover,.ddnav-panel a.lnk:hover{color:#111827;background:rgba(17,24,39,.05)}
  .ddnav-links a[aria-current],.ddnav-panel a.lnk[aria-current]{color:#111827;font-weight:600}
  .ddnav .lang-toggle{position:static;box-shadow:none;border:1px solid rgba(17,24,39,.08);padding:.15rem;flex:none}
  .ddnav .lang-toggle a{padding:.28rem .55rem;font-size:.76rem}
  .ddnav-cta{flex:none;background:#111827;color:#fff;text-decoration:none;font-weight:600;font-size:.88rem;padding:.55rem 1.05rem;border-radius:50px;white-space:nowrap;transition:background .15s}
  .ddnav-cta:hover{background:#2a5a8a}
  .ddnav-burger{display:none;flex:none;width:40px;height:40px;border:1px solid rgba(17,24,39,.1);border-radius:12px;background:#fff;cursor:pointer;align-items:center;justify-content:center}
  .ddnav-burger svg{width:20px;height:20px;stroke:#111827;stroke-width:2;fill:none;stroke-linecap:round}
  .ddnav-burger .x{display:none}
  .ddnav.open .ddnav-burger .x{display:block}.ddnav.open .ddnav-burger .bars{display:none}
  .ddnav-panel{display:none}
  .ddnav a:focus-visible,.ddnav button:focus-visible{outline:2px solid #54b3d6;outline-offset:2px}
  main.wrap > a.brand{display:none}
  [id]{scroll-margin-top:84px}
  html body main.wrap{padding-top:2.75rem}
  @media (max-width:820px){
    .ddnav-links,.ddnav-in > .ddnav-cta{display:none}
    .ddnav-burger{display:inline-flex}
    .ddnav.open .ddnav-panel{display:grid;gap:.1rem;max-width:1000px;margin:0 auto;padding:0 1.25rem 1rem}
    .ddnav-panel a.lnk{font-size:1.02rem;padding:.75rem .7rem}
    .ddnav-panel .ddnav-cta{text-align:center;margin-top:.5rem;padding:.8rem 1rem;font-size:.98rem}
    html body main.wrap{padding-top:1.75rem}
  }
  @media (prefers-reduced-motion:reduce){.ddnav,.ddnav *{transition:none!important}}
  .ddfoot{margin-top:4rem;background:#fff;border-top:1px solid rgba(17,24,39,.08);color:#4b5563;font-size:.9rem;line-height:1.55}
  .ddfoot p,.ddfoot li{margin:0;color:inherit;font-size:inherit;line-height:inherit}
  .ddfoot-in{max-width:1000px;margin:0 auto;padding:3rem 1.25rem 2.25rem;display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,3fr);gap:2.5rem}
  .ddfoot-logo{display:inline-flex;align-items:center;gap:.6rem;text-decoration:none;color:#111827;font-weight:700;font-size:1.1rem;letter-spacing:-.01em}
  .ddfoot-logo img{width:34px;height:34px;border-radius:9px;box-shadow:0 1px 4px rgba(0,0,0,.14)}
  .ddfoot-brand p{margin-top:.8rem;max-width:30ch}
  .ddfoot .ddfoot-stores{display:flex;flex-wrap:wrap;gap:.45rem;margin-top:1.1rem}
  .ddfoot-stores a{border:1px solid rgba(17,24,39,.14);border-radius:50px;padding:.32rem .8rem;font-size:.8rem;font-weight:600;color:#111827;text-decoration:none;transition:border-color .15s,background .15s}
  .ddfoot-stores a:hover{border-color:#2a5a8a;background:rgba(84,179,214,.08)}
  .ddfoot-cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:2rem 1.5rem}
  .ddfoot .ddfoot-h{font-size:.74rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#111827;margin-bottom:.85rem}
  .ddfoot ul{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
  .ddfoot ul a{color:#4b5563;text-decoration:none;transition:color .15s}
  .ddfoot ul a:hover{color:#2a5a8a;text-decoration:underline;text-underline-offset:3px}
  .ddfoot-bottom{max-width:1000px;margin:0 auto;padding:1.2rem 1.25rem 2.2rem;border-top:1px solid rgba(17,24,39,.07);display:flex;flex-wrap:wrap;gap:.7rem 1.75rem;align-items:center;font-size:.8rem;color:#6b7280}
  .ddfoot-bottom > :first-child{margin-right:auto}
  .ddfoot-acc{display:inline-flex;align-items:center;gap:.45rem}
  .ddfoot-acc img{height:14px;width:auto}
  .ddfoot-lang{display:inline-flex;gap:.2rem}
  .ddfoot-lang a{color:#6b7280;text-decoration:none;font-weight:600;padding:.15rem .4rem;border-radius:6px}
  .ddfoot-lang a:hover{color:#111827;background:rgba(17,24,39,.05)}
  .ddfoot-lang a[aria-current]{color:#111827}
  .ddfoot .ddfoot-note{flex-basis:100%;font-size:.76rem;color:#9ca3af}
  .ddfoot a:focus-visible{outline:2px solid #54b3d6;outline-offset:2px;border-radius:4px}
  @media (max-width:820px){.ddfoot-in{grid-template-columns:1fr;gap:2rem}.ddfoot-cols{grid-template-columns:repeat(2,minmax(0,1fr))}}
  @media (max-width:460px){.ddfoot-cols{grid-template-columns:1fr}}`;
  const style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  const links = ITEMS.map(k =>
    `<a data-k="${k}" href="${base}${k}/"${k === current ? ' aria-current="page"' : ""}></a>`).join("");
  const download = `<a class="ddnav-cta" data-k="download" href="${home ? "" : base}#download"></a>`;
  const bar = document.createElement("header");
  bar.className = "ddnav";
  bar.innerHTML =
    `<div class="ddnav-in">` +
      `<a class="ddnav-brand" href="${base}"><img src="${root}img/icon.png" alt=""><span>DiveDrop</span></a>` +
      `<nav class="ddnav-links" aria-label="DiveDrop">${links}</nav>` +
      `<span class="ddnav-lang"></span>` + download +
      `<button class="ddnav-burger" type="button" aria-expanded="false" aria-controls="ddnavPanel">` +
        `<svg class="bars" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>` +
        `<svg class="x" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>` +
      `</button>` +
    `</div>` +
    `<nav class="ddnav-panel" id="ddnavPanel" aria-label="DiveDrop">` +
      links.replace(/<a /g, '<a class="lnk" ') + download +
    `</nav>`;
  document.body.prepend(bar);

  if (toggle) bar.querySelector(".ddnav-lang").replaceWith(toggle);
  else bar.querySelector(".ddnav-lang").remove();

  const burger = bar.querySelector(".ddnav-burger");
  const setOpen = open => { bar.classList.toggle("open", open); burger.setAttribute("aria-expanded", String(open)); };
  burger.addEventListener("click", () => setOpen(!bar.classList.contains("open")));
  bar.querySelectorAll(".ddnav-panel a").forEach(a => a.addEventListener("click", () => setOpen(false)));
  document.addEventListener("keydown", e => { if (e.key === "Escape") setOpen(false); });

  const onScroll = () => bar.classList.toggle("scrolled", window.scrollY > 4);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  const t = L[lang] || L.en;
  bar.querySelectorAll("[data-k]").forEach(el => { el.textContent = t[el.dataset.k]; });
  burger.setAttribute("aria-label", t.menu);
})();
