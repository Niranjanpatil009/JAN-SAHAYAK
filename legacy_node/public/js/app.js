const PAGES = [['index.html','nav.home'],['find-schemes.html','nav.find'],['schemes.html','nav.browse'],['index.html#categories','nav.cats'],['about.html','nav.about']];
const SOURCES = ['https://www.myscheme.gov.in/','https://www.india.gov.in/','https://mahadbt.maharashtra.gov.in/','https://mahadbt2.maharashtra.gov.in/','https://gr.maharashtra.gov.in/','https://scholarships.gov.in/','https://www.maharashtra.gov.in/'];
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const tok = { get: () => { try { return localStorage.getItem('js_token'); } catch { return null; } },
  set: v => { try { v ? localStorage.setItem('js_token', v) : localStorage.removeItem('js_token'); } catch {} } };
async function api(path, opts = {}) {
  try { const r = await fetch('/api' + path, { ...opts, headers: { 'Content-Type': 'application/json', ...(tok.get() ? { Authorization: 'Bearer ' + tok.get() } : {}) } });
    const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.error || 'server_error'); return d; }
  catch (e) { throw e instanceof TypeError ? new Error('network') : e; }
}
const errText = e => I18N.t('e.' + e.message) || I18N.t('e.server_error');

function chrome() {
  const here = location.pathname.split('/').pop() || 'index.html', logged = !!tok.get();
  const links = PAGES.map(([h, k]) => `<a href="${h}" data-i18n="${k}" ${h === here ? 'aria-current="page"' : ''}></a>`).join('');
  $('#hdr').outerHTML = `<div class="tri"></div><header class="site"><div class="wrap bar">
   <a class="logo" href="index.html" aria-label="Jan Sahayak"><svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="#0b2a5b"/><circle cx="20" cy="20" r="6" fill="#ff9933"/><g stroke="#fff" stroke-width="1.6">${Array.from({ length: 12 }, (_, i) => { const a = i * Math.PI / 6; return `<line x1="${20 + 8 * Math.cos(a)}" y1="${20 + 8 * Math.sin(a)}" x2="${20 + 13 * Math.cos(a)}" y2="${20 + 13 * Math.sin(a)}"/>`; }).join('')}</g></svg>
   <span><b data-i18n="brand"></b><small data-i18n="tag"></small></span></a>
   <button class="burger" aria-expanded="false" aria-controls="nav" aria-label="Menu">☰</button>
   <nav class="main" id="nav" aria-label="Main">${links}
    <a class="cta" href="${logged ? 'dashboard.html' : 'auth.html'}" data-i18n="${logged ? 'nav.dash' : 'nav.login'}"></a>
    <div class="lang" role="group" aria-label="Language"><button data-l="en" lang="en">EN</button><button data-l="hi" lang="hi">हिन्दी</button></div></nav></div></header>`;
  $('#ftr').outerHTML = `<footer class="site"><div class="wrap"><div class="cols">
   <div><h4 data-i18n="brand"></h4><p data-i18n="f.about"></p></div>
   <div><h4 data-i18n="f.links"></h4><a href="schemes.html" data-i18n="nav.browse"></a><br><a href="about.html" data-i18n="nav.about"></a><br><a href="contact.html" data-i18n="p.contact"></a></div>
   <div><h4>Official</h4><a href="https://www.myscheme.gov.in/" rel="noopener" target="_blank">myScheme.gov.in</a><br><a href="https://www.india.gov.in/" rel="noopener" target="_blank">india.gov.in</a></div></div>
   <div class="legal" data-i18n="f.disc"></div></div></footer>`;
  document.querySelectorAll('.lang button').forEach(b => b.onclick = () => I18N.set(b.dataset.l));
  const bg = $('.burger'); bg.onclick = () => bg.setAttribute('aria-expanded', $('#nav').classList.toggle('open'));
}
const soon = () => `<div class="card notice"><span class="pill y" data-i18n="soon.pill"></span><h2 data-i18n="soon.h"></h2><p data-i18n="soon.p"></p><a class="btn n" href="index.html" data-i18n="back"></a></div>`;
const msg = (el, cls, text) => { el.className = 'msg ' + cls; el.textContent = text; el.setAttribute('role', cls === 'err' ? 'alert' : 'status'); };

const views = {
  about: () => `<div class="card notice" style="text-align:left"><p data-i18n="about.p"></p><h3 data-i18n="src.h"></h3><ul>${SOURCES.map(u => `<li><a href="${u}" target="_blank" rel="noopener">${u}</a></li>`).join('')}</ul></div>`,
  notfound: () => `<div class="card notice"><h2 data-i18n="p.404"></h2><a class="btn n" href="index.html" data-i18n="back"></a></div>`,
  contact: () => `<div class="card notice"><p data-i18n="contact.p"></p></div>`,
  auth: () => `<div class="card" style="max-width:480px;margin:40px auto;padding:28px"><div class="tabs" role="tablist"><button role="tab" data-m="login" aria-selected="true" data-i18n="a.login"></button><button role="tab" data-m="register" aria-selected="false" data-i18n="a.register"></button></div>
   <form class="f" id="af" novalidate><div id="nameRow" hidden><label for="fn" data-i18n="a.name"></label><input id="fn" autocomplete="name"></div>
   <label for="em" data-i18n="a.email"></label><input id="em" type="email" autocomplete="email" required>
   <label for="pw" data-i18n="a.pw"></label><input id="pw" type="password" minlength="8" autocomplete="current-password" required>
   <p><button class="btn n" style="width:100%" data-i18n="a.submit"></button></p><div id="m"></div></form></div>`,
  profile: () => `<div id="pf"><div class="spin" role="status"></div></div>`,
  dashboard: () => `<div id="dash"><div class="spin" role="status"></div></div>`,
  admin: () => `<div id="dash"><div class="spin" role="status"></div></div>`,
};
const inits = {
  profile() { if (!tok.get()) { location.href = 'auth.html'; return; } window.initProfile?.(); },
  auth() { let mode = 'login'; const f = $('#af'), m = $('#m');
    document.querySelectorAll('.tabs button').forEach(b => b.onclick = () => { mode = b.dataset.m;
      document.querySelectorAll('.tabs button').forEach(x => x.setAttribute('aria-selected', x === b)); $('#nameRow').hidden = mode === 'login'; m.textContent = ''; m.className = ''; });
    f.onsubmit = async e => { e.preventDefault(); const btn = f.querySelector('button.btn'); btn.disabled = true; btn.textContent = I18N.t('a.wait');
      try { const d = await api('/auth/' + mode, { method: 'POST', body: JSON.stringify({ full_name: $('#fn').value, email: $('#em').value, password: $('#pw').value, preferred_lang: I18N.lang }) });
        tok.set(d.token); msg(m, 'ok', I18N.t('a.regok')); location.href = mode === 'register' ? 'profile.html' : 'dashboard.html'; }
      catch (er) { msg(m, 'err', errText(er)); btn.disabled = false; btn.textContent = I18N.t('a.submit'); } }; },
  async dashboard() { await loadDash('/auth/me', u => `<div class="card" style="margin:30px 0;padding:28px"><h2>${I18N.t('d.welcome')} ${esc(u.full_name)}</h2><p><span class="pill ${u.profile_completed ? 'g' : 'y'}">${I18N.t(u.profile_completed ? 'd.complete' : 'd.incomplete')}</span></p><p>${I18N.t(u.profile_completed ? 'd.next' : 'd.incomplete_p')}</p><a class="btn p" href="profile.html">${I18N.t(u.profile_completed ? 'd.edit' : 'd.finish')}</a> <button class="btn n" id="lo">${I18N.t('nav.logout')}</button></div>`, () => { $('#lo').onclick = () => { tok.set(null); location.href = 'index.html'; }; }); },
  async admin() { await loadDash('/admin/stats', s => `<div class="grid" style="margin:30px 0"><div class="card"><h3>${I18N.t('d.users')}</h3><p style="font-size:2rem;margin:0">${s.users}</p></div><div class="card"><h3>${I18N.t('d.schemes')}</h3><p style="font-size:2rem;margin:0">${s.schemes}</p></div></div>`); },
};
async function loadDash(path, render, after) {
  const box = $('#dash'); const draw = async () => { try { const d = await api(path); box.innerHTML = render(d); I18N.apply(box); after?.(); }
    catch (e) { if (e.message === 'unauthorized') { location.href = 'auth.html'; return; } box.innerHTML = `<div class="msg err" role="alert">${esc(errText(e))}</div>`; } };
  await draw(); document.addEventListener('langchange', draw);
}
document.addEventListener('DOMContentLoaded', () => {
  chrome(); const page = document.body.dataset.page, main = $('#main');
  if (main && page !== 'home') main.innerHTML = (views[page] || soon)();
  I18N.apply(); inits[page]?.();
});
