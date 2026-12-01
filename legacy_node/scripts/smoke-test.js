// Run with the server up: npm start & npm test
const B = process.env.BASE || 'http://localhost:3000'; let fail = 0;
const ok = (n, c) => { console.log((c ? 'PASS ' : 'FAIL ') + n); if (!c) fail++; };
(async () => {
  const pages = ['index','find-schemes','schemes','students','business','farmers','women-child','employment','seniors','other-welfare','about','contact','auth','dashboard','admin'];
  for (const p of pages) ok('page ' + p, (await fetch(`${B}/${p === 'index' ? '' : p + '.html'}`)).status === 200);
  ok('404 page', (await fetch(B + '/nope')).status === 404);
  ok('path traversal blocked', (await fetch(B + '/..%2f..%2fetc/passwd')).status !== 200);
  const cats = await (await fetch(B + '/api/categories')).json(); ok('10 categories seeded', cats.length === 10);
  ok('health: no fabricated schemes', (await (await fetch(B + '/api/health')).json()).schemes === 0);
  const em = `t${Date.now()}@example.com`, post = (u, b) => fetch(B + u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) });
  const r = await post('/api/auth/register', { full_name: 'Test', email: em, password: 'password123' }); ok('register 201', r.status === 201);
  ok('duplicate 409', (await post('/api/auth/register', { full_name: 'T', email: em, password: 'password123' })).status === 409);
  ok('weak pw 400', (await post('/api/auth/register', { full_name: 'T', email: 'a@b.co', password: '123' })).status === 400);
  ok('bad login 401', (await post('/api/auth/login', { email: em, password: 'wrongwrong' })).status === 401);
  const { token } = await (await post('/api/auth/login', { email: em, password: 'password123' })).json();
  const me = await fetch(B + '/api/auth/me', { headers: { Authorization: 'Bearer ' + token } }); ok('me 200', me.status === 200);
  ok('tampered token rejected', (await fetch(B + '/api/auth/me', { headers: { Authorization: 'Bearer ' + token + 'x' } })).status === 401);
  ok('admin forbidden for citizen', (await fetch(B + '/api/admin/stats', { headers: { Authorization: 'Bearer ' + token } })).status === 403);
  const i18n = require('fs').readFileSync(__dirname + '/../public/js/i18n.js', 'utf8'); const D = new Function(i18n + ';return DICT')();
  ok('Hindi covers every English key', Object.keys(D.en).every(k => k in D.hi));
  process.exit(fail ? 1 : 0);
})();
