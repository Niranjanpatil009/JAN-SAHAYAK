// End-to-end UI test of the registration + profile form in a simulated browser.
// Needs jsdom (not a project dependency):  npm i --no-save jsdom   then  npm run test:ui   (server must be running)
const { JSDOM, VirtualConsole } = require('jsdom'); const B = process.env.BASE || 'http://localhost:3000'; let fail = 0;
const ok = (n, c) => { console.log((c ? 'PASS ' : 'FAIL ') + n); if (!c) fail++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const until = async (f, ms = 4000) => { const t = Date.now(); while (Date.now() - t < ms) { try { if (f()) return true; } catch {} await sleep(30); } return false; };
async function open(page, { token, lang } = {}) {
  const vc = new VirtualConsole(); vc.on('jsdomError', e => { if (!/navigation/i.test(e.message)) console.log('  [jsdom]', e.message); });
  const dom = await JSDOM.fromURL(`${B}/${page}`, { runScripts: 'dangerously', resources: 'usable', pretendToBeVisual: true, virtualConsole: vc,
    beforeParse(w) { w.fetch = (u, o) => fetch(new URL(u, B), o); if (token) w.localStorage.setItem('js_token', token); if (lang) w.localStorage.setItem('js_lang', lang); } });
  return dom.window;
}
const $ = (w, s) => w.document.querySelector(s), $$ = (w, s) => [...w.document.querySelectorAll(s)];
const fire = (w, el, t) => el.dispatchEvent(new w.Event(t, { bubbles: true }));
const setv = (w, id, v) => { const el = w.document.getElementById('f_' + id); if (!el) throw new Error('no field ' + id); el.value = v; fire(w, el, 'input'); fire(w, el, 'change'); };
const shown = (w, id) => { const e = w.document.getElementById('w_' + id); return !!e && !e.hidden; };
const submit = w => $(w, '#pfForm').dispatchEvent(new w.Event('submit', { bubbles: true, cancelable: true }));
const stepText = w => $(w, '.stepcount').textContent;
const api = (m, u, t, b) => fetch(B + '/api' + u, { method: m, headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + t }, body: b && JSON.stringify(b) }).then(r => r.json());

(async () => {
  // 1. Register through the real auth page
  let w = await open('auth.html'); await until(() => $(w, '#af'));
  $(w, '[data-m="register"]').click(); ok('name field appears in Register tab', !$(w, '#nameRow').hidden);
  w.document.getElementById('fn').value = 'Ramesh Jadhav'; w.document.getElementById('em').value = `ui${Date.now()}@example.com`; w.document.getElementById('pw').value = 'password123';
  $(w, '#af').dispatchEvent(new w.Event('submit', { bubbles: true, cancelable: true }));
  ok('registration stores a login token', await until(() => w.localStorage.getItem('js_token')));
  const token = w.localStorage.getItem('js_token'); w.close();

  // 2. Open the profile form
  w = await open('profile.html', { token }); ok('form loads', await until(() => $(w, '#pfForm')));
  ok('6-step progress indicator + progressbar', $$(w, '.stepper li').length === 6 && $(w, '[role=progressbar]').getAttribute('aria-valuenow') === '17');
  ok('name prefilled from registration', w.document.getElementById('f_full_name').value === 'Ramesh Jadhav');
  submit(w); await sleep(50); ok('empty step blocked with inline errors + alert banner', $$(w, '.ferr').length >= 3 && !!$(w, '.msg.err') && stepText(w).includes('1'));
  setv(w, 'date_of_birth', '1990-06-15'); const age = new Date().getFullYear() - 1990 - ((new Date().getMonth() + 1 < 6 || (new Date().getMonth() + 1 === 6 && new Date().getDate() < 15)) ? 1 : 0);
  ok('age auto-calculated from DOB: ' + age, $(w, '#age_out').textContent.includes(String(age)));
  setv(w, 'gender', 'male'); setv(w, 'marital_status', 'married');
  setv(w, 'is_disabled', 'yes'); ok('disability fields appear when "yes"', shown(w, 'disability_percentage') && shown(w, 'disability_type'));
  setv(w, 'is_disabled', 'no'); ok('…and hide again when "no"', !shown(w, 'disability_percentage'));
  submit(w); ok('step 1 → step 2 (saved to server)', await until(() => stepText(w).includes('2')));
  ok('draft persisted server-side', (await api('GET', '/profile', token)).profile.gender === 'male');

  setv(w, 'state', 'Gujarat'); ok('non-Maharashtra: district is free text', w.document.getElementById('f_district').tagName === 'INPUT');
  setv(w, 'state', 'Maharashtra'); const dsel = w.document.getElementById('f_district'); ok('Maharashtra: district is a 36-item dropdown', dsel.tagName === 'SELECT' && dsel.options.length === 37);
  setv(w, 'district', 'Nashik'); setv(w, 'taluka', 'Sinnar'); setv(w, 'village_city', 'Vavi'); setv(w, 'area_type', 'rural'); setv(w, 'maharashtra_domicile', 'yes'); submit(w);
  ok('step 2 → 3', await until(() => stepText(w).includes('3')));

  setv(w, 'caste_category', 'general'); ok('General: no certificate questions', !shown(w, 'caste_cert') && !shown(w, 'ncl_cert'));
  setv(w, 'caste_category', 'vjnt'); ok('VJNT: group, certificates, validity, NCL all appear', ['vjnt_group', 'sub_caste', 'caste_cert', 'caste_validity', 'ncl_cert'].every(k => shown(w, k)));
  submit(w); await sleep(50); ok('VJNT group is required', !!$(w, '#f_vjnt_group[aria-invalid="true"]'));
  setv(w, 'vjnt_group', 'nt_c'); setv(w, 'caste_cert', 'yes'); setv(w, 'caste_validity', 'applied'); setv(w, 'ncl_cert', 'no'); submit(w);
  ok('step 3 → 4', await until(() => stepText(w).includes('4')));

  setv(w, 'annual_family_income', '-1'); submit(w); await sleep(50); ok('negative income rejected', !!$(w, '#f_annual_family_income[aria-invalid="true"]'));
  setv(w, 'annual_family_income', '120000'); setv(w, 'monthly_personal_income', '8000'); setv(w, 'family_members', '4'); setv(w, 'bpl', 'no'); setv(w, 'ration_card', 'apl_saffron'); submit(w);
  ok('step 4 → 5', await until(() => stepText(w).includes('5')));

  setv(w, 'occupation', 'student'); ok('student: auto "currently studying" + course fields', shown(w, 'current_course') && shown(w, 'college_type') && w.document.getElementById('f_currently_studying').value === 'yes');
  setv(w, 'occupation', 'farmer'); setv(w, 'currently_studying', 'no'); ok('farmer: land fields appear, course fields hidden', shown(w, 'land_ownership') && !shown(w, 'current_course'));
  setv(w, 'land_ownership', 'landless'); ok('landless: acres hidden', !shown(w, 'land_acres')); setv(w, 'land_ownership', 'owner'); ok('owner: acres shown', shown(w, 'land_acres'));
  setv(w, 'land_acres', '2.5'); setv(w, 'education_level', 'hsc'); setv(w, 'owns_business', 'yes'); ok('business: details appear', ['business_type', 'business_registration', 'business_years', 'business_employees'].every(k => shown(w, k)));
  setv(w, 'business_type', 'agri_allied'); setv(w, 'business_registration', 'none'); setv(w, 'business_years', '2'); setv(w, 'business_employees', '0'); submit(w);
  ok('step 5 → 6 (documents)', await until(() => stepText(w).includes('6')));

  // Hindi switch mid-form keeps data
  w.eval("I18N.set('hi')"); await sleep(50); ok('Hindi: labels switch, progress text localized', /[\u0900-\u097F]/.test($(w, 'label.chk span').textContent) && stepText(w).includes('चरण'));
  w.eval("I18N.set('en')");
  const cbs = $$(w, 'input[data-k="documents"]'); ok('15 document checkboxes, no number fields', cbs.length === 15 && !$$(w, '#w_documents input[type=text],#w_documents input[type=number]').length);
  ['aadhaar', 'bank', 'ration', 'land_record'].forEach(v => { const c = cbs.find(x => x.value === v); c.checked = true; fire(w, c, 'change'); });
  submit(w); ok('final save shows success message', await until(() => $(w, '.card.notice h2')));
  let r = await api('GET', '/profile', token);
  ok('profile COMPLETE in database', r.completed && r.profile.occupation === 'farmer' && r.profile.land_acres === 2.5 && r.profile.vjnt_group === 'nt_c' && r.profile.documents.length === 4 && r.age === age);
  ok('stale student answers not stored', !r.profile.current_course); w.close();

  // 3. Edit later
  w = await open('profile.html', { token }); await until(() => $(w, '#pfForm'));
  ok('edit mode: heading + all steps clickable', $(w, '.pf-h').textContent.includes('Edit') && $$(w, '.stepper button:disabled').length === 0);
  $$(w, '.stepper button')[3].click(); await sleep(50); ok('jump to step 4 with saved values', w.document.getElementById('f_annual_family_income').value === '120000');
  setv(w, 'annual_family_income', '95000'); for (let i = 3; i < 6; i++) { submit(w); await sleep(300); }
  ok('edited income saved & profile still complete', await until(async () => true) && (await api('GET', '/profile', token)).profile.annual_family_income === 95000 && (await api('GET', '/profile', token)).completed);
  w.close();
  // 4. Dashboard reflects status
  w = await open('dashboard.html', { token }); await until(() => $(w, '#lo'));
  ok('dashboard shows "Profile complete" + edit button', $(w, '.pill.g') && $(w, 'a[href="profile.html"]').textContent.includes('Edit')); w.close();
  const t2 = (await (await fetch(B + '/api/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ full_name: 'Fresh', email: `f${Date.now()}@example.com`, password: 'password123' }) })).json()).token;
  w = await open('dashboard.html', { token: t2 }); await until(() => $(w, '#lo')); ok('new user dashboard prompts to complete profile', !!$(w, '.pill.y')); w.close();
  w = await open('profile.html'); await sleep(400); ok('profile page without login is not shown', !$(w, '#pfForm')); w.close();
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('TEST CRASH', e); process.exit(2); });
