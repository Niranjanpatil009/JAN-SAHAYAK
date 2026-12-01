const { DatabaseSync } = require('node:sqlite');
const fs = require('fs'), path = require('path');
const dbFile = process.env.DB_FILE || path.join(__dirname, '..', 'db', 'jansahayak.db');
const db = new DatabaseSync(dbFile);
db.exec(fs.readFileSync(path.join(__dirname, '..', 'db', 'schema.sql'), 'utf8'));
// Phase 2 migration: add profile columns (derived from the shared schema) to existing databases.
const PS = require('../public/js/profile-schema.js');
const have = new Set(db.prepare('PRAGMA table_info(citizen_profiles)').all().map(c => c.name));
const addCol = (n, t) => { if (!have.has(n)) db.exec(`ALTER TABLE citizen_profiles ADD COLUMN ${n} ${t}`); };
PS.fields.forEach(f => { if (f.k !== 'full_name' && f.k !== 'documents') addCol(f.k, f.t === 'number' ? (f.int ? 'INTEGER' : 'REAL') : 'TEXT'); });
addCol('documents_json', 'TEXT'); addCol('profile_completed', 'INTEGER NOT NULL DEFAULT 0'); addCol('completed_at', 'TEXT');
const cats = [['students','Students and Education','छात्र और शिक्षा'],['business','Business and Entrepreneurship','व्यापार और उद्यमिता'],
['farmers','Farmers and Agriculture','किसान और कृषि'],['women-child','Women and Child Welfare','महिला एवं बाल कल्याण'],
['unemployed-youth','Unemployed Youth','बेरोज़गार युवा'],['senior-citizens','Senior Citizens','वरिष्ठ नागरिक'],
['disability','Disability Assistance','दिव्यांग सहायता'],['healthcare','Healthcare','स्वास्थ्य सेवा'],
['housing','Housing','आवास'],['social-security','Social Security','सामाजिक सुरक्षा']];
const ins = db.prepare('INSERT OR IGNORE INTO categories(slug,name_en,name_hi) VALUES(?,?,?)');
cats.forEach(c => ins.run(...c));
module.exports = db;
