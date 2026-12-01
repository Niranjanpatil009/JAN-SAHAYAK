const db = require('./db'), S = require('../public/js/profile-schema.js');
const COLS = S.fields.filter(f => f.k !== 'full_name' && f.k !== 'documents');
const toDb = (k, v) => v == null ? null : k === 'is_disabled' ? (v === 'yes' ? 1 : 0) : v;
function getProfile(uid) {
  const u = db.prepare('SELECT full_name FROM users WHERE id=?').get(uid);
  const r = db.prepare('SELECT * FROM citizen_profiles WHERE user_id=?').get(uid) || {};
  const p = { full_name: u?.full_name || '' };
  for (const f of COLS) { const v = r[f.k]; if (v == null) continue; p[f.k] = f.k === 'is_disabled' ? (v ? 'yes' : 'no') : v; }
  p.documents = r.documents_json ? JSON.parse(r.documents_json) : [];
  return { profile: p, completed: !!r.profile_completed, age: S.ageFromDob(p.date_of_birth) };
}
/** Partial saves allowed (one step at a time). Hidden conditional answers are discarded so stale data never lingers. */
function saveProfile(uid, incoming, wantComplete) {
  const inc = S.clean(incoming), cur = getProfile(uid).profile, merged = { ...cur, ...inc };
  const errs = S.validate(merged, { only: Object.keys(inc) });
  if (wantComplete) Object.assign(errs, S.validate(merged, { strict: true }));
  if (Object.keys(errs).length) return { ok: false, fields: errs };
  for (const f of S.fields) if (!S.visible(f, merged)) merged[f.k] = f.t === 'checks' ? [] : null;
  const done = Object.keys(S.validate(merged, { strict: true })).length === 0;
  db.prepare('INSERT OR IGNORE INTO citizen_profiles(user_id) VALUES(?)').run(uid);
  db.prepare(`UPDATE citizen_profiles SET ${COLS.map(f => f.k + '=?').join(',')}, documents_json=?, profile_completed=?,
    completed_at=CASE WHEN ? THEN COALESCE(completed_at,CURRENT_TIMESTAMP) ELSE NULL END, updated_at=CURRENT_TIMESTAMP WHERE user_id=?`)
    .run(...COLS.map(f => toDb(f.k, merged[f.k])), JSON.stringify(merged.documents || []), done ? 1 : 0, done ? 1 : 0, uid);
  if (merged.full_name) db.prepare('UPDATE users SET full_name=? WHERE id=?').run(merged.full_name, uid);
  return { ok: true, completed: done, age: S.ageFromDob(merged.date_of_birth) };
}
module.exports = { getProfile, saveProfile };
