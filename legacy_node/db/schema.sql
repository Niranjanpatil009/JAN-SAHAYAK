PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'citizen' CHECK(role IN('citizen','admin')),
  preferred_lang TEXT NOT NULL DEFAULT 'en' CHECK(preferred_lang IN('en','hi')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
-- Phase 2 fills these in (multi-step profile form). All nullable by design.
CREATE TABLE IF NOT EXISTS citizen_profiles(
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  date_of_birth TEXT, gender TEXT, state TEXT, district TEXT, area_type TEXT,
  annual_family_income INTEGER, caste_category TEXT, education_level TEXT, occupation TEXT,
  is_disabled INTEGER, marital_status TEXT, extra_json TEXT,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS categories(
  id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, name_en TEXT NOT NULL, name_hi TEXT NOT NULL);
-- Empty on purpose: no scheme is added until verified against official sources.
CREATE TABLE IF NOT EXISTS schemes(
  id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE,
  name_en TEXT NOT NULL, name_hi TEXT, description_en TEXT, description_hi TEXT,
  govt_level TEXT NOT NULL CHECK(govt_level IN('central','state','ut')),
  state TEXT, department TEXT, category_id INTEGER REFERENCES categories(id),
  beneficiaries TEXT, age_min INTEGER, age_max INTEGER, income_limit INTEGER,
  caste_categories TEXT, education TEXT, occupation TEXT, gender TEXT, domicile TEXT,
  other_criteria TEXT, benefits TEXT, documents TEXT,
  apply_url TEXT, guidelines_url TEXT,
  application_status TEXT NOT NULL DEFAULT 'unknown' CHECK(application_status IN('open','closed','upcoming','unknown')),
  source_url TEXT, last_verified TEXT,
  verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK(verification_status IN('unverified','verified')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_schemes_level_state ON schemes(govt_level,state);
CREATE INDEX IF NOT EXISTS idx_schemes_category ON schemes(category_id);
CREATE TABLE IF NOT EXISTS saved_schemes(
  user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, scheme_id INTEGER REFERENCES schemes(id) ON DELETE CASCADE,
  saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(user_id,scheme_id));
