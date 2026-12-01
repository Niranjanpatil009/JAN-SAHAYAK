/* Multi-step citizen profile form. Rendering, conditional logic and validation all come from PROFILE_SCHEMA. */
(function () {
  const S = PROFILE_SCHEMA, N = S.steps.length;
  let data = {}, step = 0, completed = false, errors = {}, busy = false, banner = null, done = false;
  const L = () => I18N.lang, lab = o => o[L()] || o.en, T = k => I18N.t(k), oi = () => (L() === 'hi' ? 2 : 1);
  const root = () => document.getElementById('pf');
  const stepFields = i => S.fields.filter(f => f.step === i);
  const firstIncomplete = () => { for (let i = 0; i < N; i++) if (Object.keys(S.validate(data, { strict: true, only: stepFields(i).map(f => f.k) })).length) return i; return 0; };

  function control(fd) {
    const id = 'f_' + fd.k, v = data[fd.k] ?? '', err = errors[fd.k];
    const aria = `id="${id}" name="${fd.k}" data-k="${fd.k}" ${fd.req ? 'aria-required="true"' : ''} ${err ? 'aria-invalid="true"' : ''} aria-describedby="${[fd.help && id + '_h', err && id + '_e'].filter(Boolean).join(' ')}"`;
    const options = (list) => `<option value="">${T('pf.select')}</option>` + list.map(o => `<option value="${esc(o[0])}" ${String(v) === o[0] ? 'selected' : ''}>${esc(o[oi()])}</option>`).join('');
    let c = '';
    if (fd.t === 'select') c = `<select ${aria}>${options(fd.o)}</select>`;
    else if (fd.t === 'district') c = data.state === 'Maharashtra' ? `<select ${aria}>${options(S.MH)}</select>` : `<input ${aria} type="text" maxlength="${fd.max}" value="${esc(v)}" autocomplete="address-level2">`;
    else if (fd.t === 'text') c = `<input ${aria} type="text" maxlength="${fd.max}" value="${esc(v)}" ${fd.ac ? `autocomplete="${fd.ac}"` : ''}>`;
    else if (fd.t === 'date') c = `<input ${aria} type="date" min="1900-01-01" max="${new Date().toISOString().slice(0, 10)}" value="${esc(v)}" autocomplete="${fd.ac || 'off'}"><output class="agebox" id="age_out" for="${id}">${ageText()}</output>`;
    else if (fd.t === 'number') { const inp = `<input ${aria} type="number" inputmode="${fd.int ? 'numeric' : 'decimal'}" min="${fd.min}" max="${fd.max}" step="${fd.int ? 1 : 0.01}" value="${esc(v)}">`; c = fd.money ? `<div class="amt"><span aria-hidden="true">₹</span>${inp}</div>` : inp; }
    return c;
  }
  const ageText = () => { const a = S.ageFromDob(data.date_of_birth); return a !== null && a >= 0 && a <= 120 ? `${T('pf.age')}: <b>${a}</b> ${T('pf.years')}` : ''; };
  function inner(fd) {
    const id = 'f_' + fd.k, err = errors[fd.k];
    const help = fd.help ? `<p class="help" id="${id}_h">${esc(lab(fd.help))}</p>` : '', e = err ? `<p class="ferr" id="${id}_e" role="alert">${esc(T('v.' + err))}</p>` : '';
    if (fd.t === 'checks') { const sel = data[fd.k] || [];
      return `<fieldset><legend>${esc(lab(fd.l))}</legend>${help}<div class="checks">${fd.o.map(o => `<label class="chk"><input type="checkbox" data-k="${fd.k}" value="${o[0]}" ${sel.includes(o[0]) ? 'checked' : ''}> <span>${esc(o[oi()])}</span></label>`).join('')}</div></fieldset>`; }
    return `<label for="${id}">${esc(lab(fd.l))}${fd.req ? ' <span class="req" aria-hidden="true">*</span>' : ''}</label>${control(fd)}${help}${e}`;
  }
  function stepper() {
    const pct = Math.round((step + 1) / N * 100);
    return `<nav aria-label="${T('pf.progress')}"><ol class="stepper">${S.steps.map((s, i) => `<li class="${i < step ? 'done' : ''} ${i === step ? 'cur' : ''}"><button type="button" data-go="${i}" ${i === step ? 'aria-current="step"' : ''} ${i > step && !completed ? 'disabled' : ''}><span class="n">${i < step ? '✓' : i + 1}</span><span class="t">${esc(lab(s.t))}</span></button></li>`).join('')}</ol></nav>
     <div class="pbar" role="progressbar" aria-label="${T('pf.progress')}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><span style="width:${pct}%"></span></div>
     <p class="stepcount">${T('pf.step')} ${step + 1} ${T('pf.of')} ${N} — <b>${esc(lab(S.steps[step].t))}</b></p>`;
  }
  function render(focus) {
    if (!root()) return;
    if (done) { root().innerHTML = `<div class="card notice"><span class="pill g">✓</span><h2>${T('pf.saved')}</h2></div>`; return; }
    const last = step === N - 1;
    root().innerHTML = `<div class="pf-wrap"><h2 class="pf-h">${T(completed ? 'pf.edit' : 'pf.h')}</h2><p>${T('pf.intro')}</p><p class="privacy">🔒 ${T('pf.priv')}</p>${stepper()}
     <form id="pfForm" novalidate>${banner ? `<div class="msg err" role="alert">${esc(banner)}</div>` : ''}<div class="fgrid">
      ${stepFields(step).map(fd => `<div class="fld ${fd.t === 'checks' ? 'wide' : ''}" id="w_${fd.k}" ${S.visible(fd, data) ? '' : 'hidden'}>${inner(fd)}</div>`).join('')}</div>
      <p class="help">${T('pf.req')}</p>
      <div class="nav-btns">${step > 0 ? `<button type="button" class="btn s2" data-act="back">${T('pf.back')}</button>` : '<span></span>'}<button type="submit" class="btn n" ${busy ? 'disabled' : ''}>${busy ? T('a.wait') : T(last ? (completed ? 'pf.savech' : 'pf.save') : 'pf.next')}</button></div></form></div>`;
    if (focus) { const el = root().querySelector('[aria-invalid="true"]') || root().querySelector('.pf-h'); if (el) { el.setAttribute('tabindex', '-1'); el.focus({ preventScroll: false }); } }
  }
  function onInput(e) {
    const k = e.target.dataset?.k; if (!k) return; const fd = S.fields.find(f => f.k === k);
    if (fd.t === 'checks') data[k] = [...root().querySelectorAll(`input[data-k="${k}"]:checked`)].map(x => x.value); else data[k] = e.target.value;
    if (errors[k]) { delete errors[k]; const w = document.getElementById('w_' + k); w.querySelector('.ferr')?.remove(); e.target.removeAttribute('aria-invalid'); }
    if (k === 'date_of_birth') document.getElementById('age_out').innerHTML = ageText();
    if (k === 'occupation' && e.target.value === 'student' && !data.currently_studying) { data.currently_studying = 'yes'; const c = document.getElementById('f_currently_studying'); if (c) c.value = 'yes'; }
    if (e.type === 'input' && e.target.tagName === 'SELECT') return;
    for (const f of stepFields(step)) { const w = document.getElementById('w_' + f.k); if (w) w.hidden = !S.visible(f, data); }
    if (k === 'state') { data.district = ''; delete errors.district; const w = document.getElementById('w_district'); if (w) w.innerHTML = inner(S.fields.find(f => f.k === 'district')); }
  }
  async function save(keys, complete) {
    const payload = {}; keys.forEach(k => { payload[k] = data[k]; });
    try { const r = await api('/profile', { method: 'PUT', body: JSON.stringify({ data: payload, complete }) }); completed = r.completed; return r; }
    catch (e) { throw e; }
  }
  async function submit(ev) {
    ev.preventDefault(); if (busy) return; banner = null;
    const keys = stepFields(step).map(f => f.k), errs = S.validate(data, { strict: true, only: keys });
    if (Object.keys(errs).length) { errors = errs; banner = T('pf.fix'); render(true); return; }
    errors = {}; busy = true; render();
    try {
      const last = step === N - 1; const r = await save(last ? S.fields.map(f => f.k) : keys, last);
      busy = false;
      if (last) { done = true; render(); setTimeout(() => { location.href = 'dashboard.html'; }, 1400); return; }
      step++; render(true);
    } catch (e) { busy = false; handleErr(e); }
  }
  function handleErr(e) {
    if (e.message === 'unauthorized') { location.href = 'auth.html'; return; }
    banner = errText(e); render(true);
  }
  async function init() {
    const box = root(); if (!box) return;
    try { const r = await api('/profile'); data = r.profile; completed = r.completed; step = completed ? 0 : firstIncomplete(); }
    catch (e) { if (e.message === 'unauthorized') { location.href = 'auth.html'; return; } box.innerHTML = `<div class="msg err" role="alert">${esc(errText(e))}</div>`; return; }
    box.addEventListener('submit', e => { if (e.target.id === 'pfForm') submit(e); });
    box.addEventListener('input', onInput); box.addEventListener('change', onInput);
    box.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || b.disabled) return;
      if (b.dataset.act === 'back') { step--; banner = null; errors = {}; render(true); } else if (b.dataset.go !== undefined) { step = +b.dataset.go; banner = null; errors = {}; render(true); } });
    document.addEventListener('langchange', () => render());
    render();
  }
  window.initProfile = init;
})();
