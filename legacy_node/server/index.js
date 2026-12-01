const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto');
const db = require('./db'), profile = require('./profile');
const PORT = process.env.PORT || 3000, PUB = path.join(__dirname, '..', 'public');
const secretFile = path.join(__dirname, '..', 'db', '.secret');
const SECRET = process.env.AUTH_SECRET || (fs.existsSync(secretFile) ? fs.readFileSync(secretFile, 'utf8')
  : (() => { const s = crypto.randomBytes(32).toString('hex'); fs.writeFileSync(secretFile, s, { mode: 0o600 }); return s; })());
const MIME = { '.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.svg':'image/svg+xml','.png':'image/png','.ico':'image/x-icon','.json':'application/json' };

const b64 = b => Buffer.from(b).toString('base64url');
const sign = p => { const body = b64(JSON.stringify({ ...p, exp: Date.now() + 7 * 864e5 }));
  return body + '.' + crypto.createHmac('sha256', SECRET).update(body).digest('base64url'); };
function verify(t) { if (!t) return null; const [body, sig] = t.split('.');
  const good = crypto.createHmac('sha256', SECRET).update(body || '').digest('base64url');
  if (!sig || sig.length !== good.length || !crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(good))) return null;
  const p = JSON.parse(Buffer.from(body, 'base64url')); return p.exp > Date.now() ? p : null; }
const hash = pw => { const s = crypto.randomBytes(16).toString('hex'); return s + ':' + crypto.scryptSync(pw, s, 64).toString('hex'); };
const check = (pw, h) => { const [s, k] = h.split(':'); return crypto.timingSafeEqual(crypto.scryptSync(pw, s, 64), Buffer.from(k, 'hex')); };
const send = (res, code, obj) => { res.writeHead(code, { 'Content-Type': 'application/json', 'X-Content-Type-Options': 'nosniff' }); res.end(JSON.stringify(obj)); };
const body = req => new Promise((ok, no) => { let d = ''; req.on('data', c => { d += c; if (d.length > 1e5) req.destroy(); });
  req.on('end', () => { try { ok(d ? JSON.parse(d) : {}); } catch { no(new Error('bad_json')); } }); });
const authUser = req => { const p = verify((req.headers.authorization || '').replace('Bearer ', '')); return p && db.prepare('SELECT id,full_name,email,role,preferred_lang,(SELECT profile_completed FROM citizen_profiles WHERE user_id=users.id) AS profile_completed FROM users WHERE id=?').get(p.id); };

const routes = {
  'GET /api/health': async () => [200, { status: 'ok', app: 'Jan Sahayak', schemes: db.prepare('SELECT COUNT(*) n FROM schemes').get().n }],
  'GET /api/categories': async () => [200, db.prepare('SELECT slug,name_en,name_hi FROM categories').all()],
  'POST /api/auth/register': async req => { const { full_name, email, password, preferred_lang } = await body(req);
    if (!full_name?.trim() || !/^\S+@\S+\.\S+$/.test(email || '')) return [400, { error: 'invalid_input' }];
    if (!password || password.length < 8) return [400, { error: 'weak_password' }];
    if (db.prepare('SELECT 1 FROM users WHERE email=?').get(email.toLowerCase())) return [409, { error: 'email_exists' }];
    const r = db.prepare('INSERT INTO users(full_name,email,password_hash,preferred_lang) VALUES(?,?,?,?)')
      .run(full_name.trim(), email.toLowerCase(), hash(password), preferred_lang === 'hi' ? 'hi' : 'en');
    db.prepare('INSERT INTO citizen_profiles(user_id) VALUES(?)').run(r.lastInsertRowid);
    return [201, { token: sign({ id: Number(r.lastInsertRowid) }) }]; },
  'POST /api/auth/login': async req => { const { email, password } = await body(req);
    const u = db.prepare('SELECT * FROM users WHERE email=?').get((email || '').toLowerCase());
    if (!u || !check(password || '', u.password_hash)) return [401, { error: 'invalid_credentials' }];
    return [200, { token: sign({ id: u.id }) }]; },
  'GET /api/auth/me': async req => { const u = authUser(req); return u ? [200, u] : [401, { error: 'unauthorized' }]; },
  'GET /api/profile': async req => { const u = authUser(req); return u ? [200, profile.getProfile(u.id)] : [401, { error: 'unauthorized' }]; },
  'PUT /api/profile': async req => { const u = authUser(req); if (!u) return [401, { error: 'unauthorized' }];
    const b = await body(req); const r = profile.saveProfile(u.id, b.data || {}, !!b.complete);
    return r.ok ? [200, r] : [400, { error: 'validation', fields: r.fields }]; },
  'GET /api/admin/stats': async req => { const u = authUser(req); if (!u) return [401, { error: 'unauthorized' }];
    if (u.role !== 'admin') return [403, { error: 'forbidden' }];
    return [200, { users: db.prepare('SELECT COUNT(*) n FROM users').get().n, schemes: db.prepare('SELECT COUNT(*) n FROM schemes').get().n }]; },
};

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'); const key = req.method + ' ' + url.pathname;
  try {
    if (url.pathname.startsWith('/api/')) { const h = routes[key];
      if (!h) return send(res, 404, { error: 'not_found' }); const [c, o] = await h(req); return send(res, c, o); }
    const f = path.normalize(path.join(PUB, url.pathname === '/' ? 'index.html' : url.pathname));
    if (!f.startsWith(PUB)) { res.writeHead(403); return res.end(); }
    if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404, { 'Content-Type': 'text/html; charset=utf-8' }); return res.end(fs.readFileSync(path.join(PUB, '404.html'))); }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream', 'X-Content-Type-Options': 'nosniff' });
    fs.createReadStream(f).pipe(res);
  } catch (e) { send(res, e.message === 'bad_json' ? 400 : 500, { error: e.message === 'bad_json' ? 'bad_json' : 'server_error' }); }
}).listen(PORT, () => console.log('Jan Sahayak running at http://localhost:' + PORT));
