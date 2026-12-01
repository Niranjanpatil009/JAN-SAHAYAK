// Phase 2 tests. Run with the server up: npm run test:profile
const S = require('../public/js/profile-schema.js'), B = process.env.BASE || 'http://localhost:3000'; let fail = 0;
const ok = (n, c) => { console.log((c ? 'PASS ' : 'FAIL ') + n); if (!c) fail++; };
const call = (m, u, b, t) => fetch(B + u, { method: m, headers: { 'Content-Type': 'application/json', ...(t ? { Authorization: 'Bearer ' + t } : {}) }, body: b ? JSON.stringify(b) : undefined }).then(async r => ({ s: r.status, j: await r.json() }));
const user = async tag => { const r = await call('POST', '/api/auth/register', { full_name: 'Test ' + tag, email: `${tag}${Date.now()}@example.com`, password: 'password123' }); return r.j.token; };
const base = { full_name: 'Asha Patil', date_of_birth: '2003-05-14', gender: 'female', marital_status: 'single', is_disabled: 'no', state: 'Maharashtra', district: 'Nashik', taluka: 'Nashik', village_city: 'Nashik Road', area_type: 'urban', maharashtra_domicile: 'yes', caste_category: 'obc', caste_cert: 'yes', caste_validity: 'applied', ncl_cert: 'yes', annual_family_income: 250000, monthly_personal_income: 0, family_members: 5, bpl: 'no', ration_card: 'apl_white', occupation: 'student', education_level: 'hsc', currently_studying: 'yes', current_course: 'B.Sc.', academic_year: '1', college_type: 'govt', owns_business: 'no', documents: ['aadhaar', 'bank', 'income'] };
(async () => {
  // ---- schema integrity
  ok('every label & option has Hindi', S.fields.every(f => f.l.hi && (f.o || []).every(o => o[1] && o[2]) && (!f.help || f.help.hi)));
  ok('all 29 requested areas covered', ['full_name','date_of_birth','gender','state','district','taluka','village_city','area_type','maharashtra_domicile','caste_category','sub_caste','caste_cert','caste_validity','ncl_cert','annual_family_income','monthly_personal_income','bpl','ration_card','occupation','education_level','current_course','academic_year','college_type','marital_status','is_disabled','disability_percentage','land_ownership','land_acres','owns_business','business_type','family_members','documents'].every(k => S.fields.some(f => f.k === k)));
  ok('no Aadhaar number / OTP / bank-detail fields', !S.fields.some(f => /aadhaar_?n|otp|account|ifsc|pan_?n/i.test(f.k)));
  ok('age calc (leap/birthday edge)', S.ageFromDob('2000-02-29', new Date(2026, 1, 28)) === 25 && S.ageFromDob('2000-02-29', new Date(2026, 2, 1)) === 26 && S.ageFromDob('2026-13-40') === null);
  const D = new Function(require('fs').readFileSync(__dirname + '/../public/js/i18n.js', 'utf8') + ';return DICT')();
  ok('Hindi covers every English UI key', Object.keys(D.en).every(k => k in D.hi));
  // ---- auth required
  ok('profile needs login', (await call('GET', '/api/profile')).s === 401 && (await call('PUT', '/api/profile', {})).s === 401);
  // ---- full registration journey, step by step (as the UI does)
  const t = await user('a'); let r = await call('GET', '/api/profile', null, t);
  ok('new profile is incomplete, name prefilled', !r.j.completed && r.j.profile.full_name.startsWith('Test'));
  r = await call('PUT', '/api/profile', { data: { date_of_birth: '2999-01-01' } }, t); ok('future DOB rejected', r.s === 400 && r.j.fields.date_of_birth === 'future');
  r = await call('PUT', '/api/profile', { data: { full_name: '12345' } }, t); ok('bad name rejected', r.s === 400);
  const steps = S.steps.map((_, i) => S.fields.filter(f => f.step === i).map(f => f.k));
  for (let i = 0; i < steps.length; i++) { const d = {}; steps[i].forEach(k => { if (k in base) d[k] = base[k]; });
    r = await call('PUT', '/api/profile', { data: d, complete: i === steps.length - 1 }, t); ok(`step ${i + 1} saved (${r.s})`, r.s === 200); }
  ok('profile marked complete, age computed', r.j.completed === true && r.j.age >= 22);
  r = await call('GET', '/api/profile', null, t); const p = r.j.profile;
  ok('values persisted & typed', p.annual_family_income === 250000 && p.district === 'Nashik' && p.is_disabled === 'no' && p.documents.length === 3);
  ok('hidden fields not stored (no disability/land/business)', !p.disability_percentage && !p.land_ownership && !p.business_type);
  ok('/auth/me shows profile_completed', (await call('GET', '/api/auth/me', null, t)).j.profile_completed === 1);
  // ---- edit later + conditional logic
  r = await call('PUT', '/api/profile', { data: { occupation: 'farmer', currently_studying: 'no' } }, t);
  ok('switching to farmer → incomplete until land details given', r.s === 200 && r.j.completed === false);
  r = await call('GET', '/api/profile', null, t); ok('student fields cleared after "not studying"', !r.j.profile.current_course && !r.j.profile.college_type);
  r = await call('PUT', '/api/profile', { data: { land_ownership: 'owner', land_acres: 3.5 }, complete: true }, t); ok('farmer + land → complete again', r.s === 200 && r.j.completed);
  r = await call('PUT', '/api/profile', { data: { land_ownership: 'landless' } }, t); r = await call('GET', '/api/profile', null, t); ok('landless clears acres', !r.j.profile.land_acres);
  r = await call('PUT', '/api/profile', { data: { annual_family_income: 180000, full_name: 'Asha P. Patil' } }, t); r = await call('GET', '/api/profile', null, t);
  ok('simple edit persists (income + name)', r.j.profile.annual_family_income === 180000 && r.j.profile.full_name === 'Asha P. Patil');
  // ---- validation negatives
  const bad = async (d, key, code) => { const x = await call('PUT', '/api/profile', { data: d }, t); ok(`reject ${key}=${JSON.stringify(d[key])}`, x.s === 400 && x.j.fields[key] === (code || x.j.fields[key]) && !!x.j.fields[key]); };
  await bad({ annual_family_income: -5 }, 'annual_family_income'); await bad({ annual_family_income: 'abc' }, 'annual_family_income'); await bad({ family_members: 0 }, 'family_members');
  await bad({ state: 'Atlantis' }, 'state'); await bad({ district: 'Gotham' }, 'district'); await bad({ caste_category: 'xyz' }, 'caste_category'); await bad({ documents: ['hack'] }, 'documents');
  r = await call('PUT', '/api/profile', { data: { is_disabled: 'yes', disability_percentage: 150, disability_type: 'visual' } }, t); ok('disability % > 100 rejected', r.s === 400 && r.j.fields.disability_percentage === 'range');
  r = await call('PUT', '/api/profile', { data: { state: 'Gujarat', district: 'Surat', password_hash: 'x', role: 'admin' } }, t); ok('non-Maharashtra free-text district OK; unknown keys ignored', r.s === 200);
  ok('cannot escalate role via profile', (await call('GET', '/api/auth/me', null, t)).j.role === 'citizen');
  ok('invalid JSON → 400', (await fetch(B + '/api/profile', { method: 'PUT', headers: { Authorization: 'Bearer ' + t }, body: '{bad' })).status === 400);
  // ---- other personas
  const mk = async (tag, extra) => { const tk = await user(tag); const x = await call('PUT', '/api/profile', { data: { ...base, ...extra }, complete: true }, tk); return x; };
  ok('self-employed non-Maharashtra business owner', (await mk('b', { occupation: 'self_employed', currently_studying: 'no', owns_business: 'yes', business_type: 'trade', business_registration: 'udyam', business_years: 3, business_employees: 2, state: 'Gujarat', district: 'Surat', maharashtra_domicile: 'no' })).j.completed === true);
  ok('VJNT + disability persona', (await mk('c', { caste_category: 'vjnt', vjnt_group: 'nt_b', is_disabled: 'yes', disability_type: 'locomotor', disability_percentage: 55 })).j.completed === true);
  r = await mk('d', { caste_category: 'vjnt' }); ok('VJNT without group → required error', r.s === 400 && r.j.fields.vjnt_group === 'required');
  ok('General category needs no certificates', (await mk('e', { caste_category: 'general', caste_cert: undefined, caste_validity: undefined, ncl_cert: undefined })).j.completed === true);
  process.exit(fail ? 1 : 0);
})();
