# JAN SAHAYAK – Project Progress
*Government Schemes, Reaching Every Citizen.*  ·  Goal: a Python + AI portfolio project (Django · eligibility engine · LLM + RAG)

## Roadmap status
| # | Phase | Status |
|---|---|---|
| 1 | Inspect existing project, architecture report | ✅ done |
| 2 | **Django project setup, database config, basic bilingual website** | ✅ **done (this update)** |
| 3 | **Accounts + full multi-step citizen profile** | ✅ **done (this update)** |
| 4 | Scheme models, verification workflow, admin panel, first verified schemes | ⏳ next |
| 5 | Pure-Python eligibility engine (GREEN / YELLOW / RED) | |
| 6 | Search, filters, dashboard, printable report | |
| 7 | Gemini assistant (LLM extracts facts → Python decides → LLM explains) | |
| 8 | RAG over official PDFs (embeddings + vector DB) | |
| 9 | Analytics (pandas / numpy) | |
| 10 | Security hardening, CI, deployment, docs | |

## Phase 2 – COMPLETE: Django foundation
**Done**
- Git repository with history: prototype snapshot → move to `legacy_node/` (nothing deleted) → Django skeleton → translations
- Django 5.2 LTS project: `config/settings/{base,dev,prod}.py`, secrets via `.env`, SQLite by default, PostgreSQL selectable by environment
- Custom `accounts.User` (e-mail login, roles citizen / reviewer / admin, preferred language) + customised Django admin
- All **17 required pages** as routes (Home, Find, All Schemes, 7 category pages, AI Assistant, Scheme Details, Login/Registration, Citizen Dashboard, Admin Dashboard, About, Contact). Real: Home and About. Others are honest placeholders labelled with the phase that builds them
- Bootstrap 5.3.9 vendored locally (no CDN), Jan Sahayak brand layer, responsive header with category dropdown, accessible skip-link / landmarks / focus styles
- English ⇄ हिन्दी switch (cookie, CSRF-protected POST, open-redirect safe), 77 strings translated, `.mo` compiled and committed
- Security: CSRF, X-Frame-Options, nosniff, prod settings (HTTPS redirect, secure cookies, HSTS) and `check --deploy` clean
- **61 automated tests passing** + live HTTP test against the running dev server (pages, static files, language persistence, CSRF 403)

**Run:** see `README.md`.  **Learning notes + interview questions:** `docs/PHASE2_LEARNING.md`.

**Decisions to review**
- Login is by **e-mail** (no username). Changing this later would need a migration.
- Language is stored in a cookie (URLs have no `/hi/` prefix). Simple; can move to `i18n_patterns` if SEO per language matters.
- HSTS preload defaults off (a deliberate, hard-to-undo opt-in).
- DRF is not installed yet; it is added in Phase 6/7 when the first API appears.

**Known limits**
- Layout verified by HTML tests and live HTTP checks, **not visually in a browser** here – please open the site and report anything odd.
- PostgreSQL config is tested for correctness only; a live PostgreSQL run needs your machine (none in my sandbox).
- Hindi still needs native-speaker review. Login/Register, Dashboard and Admin Dashboard pages are placeholders until Phases 3–6.

## Phase 3 – COMPLETE: Accounts + citizen profile
**Done**
- Registration (name, e-mail, password with Django's 4 validators, **consent checkbox** → stores time + notice version), login by e-mail (case-insensitive), logout (POST + CSRF), open-redirect-safe `next`
- **7-step profile wizard**, 63 questions (35 conditional, 52 required when visible): Personal · Location · Category · Income & Family · Occupation · Education · More about you (+ documents checklist)
  - all 29 items from your first list **plus** the new ones in your Python spec: PIN code, minority community (optional), EWS certificate, income source & certificate, dependents, UDID, construction-worker registration, farmer registration & irrigation, project cost & loan need, skills / training / employment registration, course stream, institution, percentage/CGPA, admission status, current scholarship, hostel, SHG, previous benefits
  - age auto-calculated (live in the browser, authoritative on the server); Maharashtra district list (36) with suggestions; progress stepper + bar; resume where you stopped; edit any step later
- **Privacy:** Privacy & Consent page; never asks Aadhaar / bank numbers / OTP (a test scans for it); **Download my data** (JSON); **Delete my account** (password + confirmation → everything removed by DB cascade); staff see profiles read-only
- All 63 labels, ~190 options, help texts, errors and pages in English + हिन्दी (432 catalog strings)
- Reused from the Node prototype: all 37 field definitions, 36 districts/36 states, 224 Hindi strings, the test scenarios (now `tests/test_profile_flow.py`)

**Quality**
- **145 automated tests** (+1 browser-script test when Node + jsdom are installed): spec consistency, model↔spec agreement, ~490-case **Python-vs-JavaScript rule parity**, 30 browser checks, full registration journey, 27 invalid-input cases, conditional logic, XSS escaping, CSRF, access control, user isolation, export, deletion
- Live HTTP run against the dev server: register → 7 steps → dashboard → export → Hindi → delete (0 rows left)
- **Bug found & fixed during testing:** gettext's fuzzy matching had put 24 wrong Hindi translations (e.g. "Government employee" showed "All Government Schemes"). All fixed; two new tests prevent a repeat

**Decisions to review**
- Yes/No/Not-sure answers are stored as text codes (`yes`/`no`/`unsure`) because "Not sure" matters for the YELLOW result in Phase 5
- Minority community is optional and explained on the form; sub-caste optional; VJNT group required for VJNT
- District uses a text box with a suggestion list for Maharashtra (accepts only listed districts) rather than a dropdown
- Dashboard shows an honest "eligibility results will appear once the engine is ready" card; nothing is faked

**Known limits**
- Not yet: password reset by e-mail, login rate-limiting / lockout, e-mail verification (planned for Phase 10 hardening)
- Layout still verified by HTML/DOM tests and live HTTP checks, not in a real phone browser — please try `/profile/step/1/` on your mobile
- Hindi needs native-speaker review (new strings especially). Admin dashboard, scheme pages, search are still placeholders

**Docs:** `docs/PHASE3_LEARNING.md` (concepts + 8 interview questions) · `README.md` (run/test commands)

## Phase 4 – Proposed
Scheme database: `Scheme`, `SchemeSource`, `EligibilityRule`, `SchemeDocumentRequired`, `GuidelineDocument`; status workflow Draft → Verification Pending → Verified → Published → Closed/Archived with maker–checker (author ≠ verifier); admin panel with inline rules; audit history; scheme list/detail pages that show "Verification Pending" honestly; first 10–15 schemes entered **only after checking the official source page** (I will fetch each official page and cite it).

---
# Archive: Node.js prototype (old "Phase 1–2", now in `legacy_node/`)

## Phase 1 – COMPLETE
**Stack:** Node.js 22 (zero npm dependencies) · built-in SQLite (`node:sqlite`) · vanilla HTML/CSS/JS frontend.
Chosen because it runs with no install, no paid services, and keeps limited-AI-usage builds cheap. Backend (`server/`) and frontend (`public/`) are separate, so either can be swapped later (e.g. to PostgreSQL / Next.js) without touching the other.

### Done
- Architecture, branding (navy / saffron / white; green-yellow-red eligibility colours), logo, responsive design
- Homepage: hero, 10 category cards, 5-step "How it works", eligibility colour legend
- Header/footer/navigation shared across all pages, mobile menu, skip-link, focus styles
- EN / हिन्दी switcher (persisted in localStorage, applies to every page incl. errors and dashboards)
- 15 pages (all in your list) + 404; Login/Register, Citizen Dashboard and Admin Dashboard are functional shells
- Auth: scrypt password hashing, HMAC-signed 7-day tokens, role check (citizen/admin)
- DB schema (`db/schema.sql`): users, citizen_profiles, categories (10 seeded), schemes (all 22 fields from the brief + verification status), saved_schemes
- **No schemes added** – the table is empty by design
- Automated smoke test: 27 checks pass (pages, 404, path traversal, auth, tampering, role guard, Hindi key coverage)

### Run
```
npm start        # http://localhost:3000   (Node >= 22.13)
npm test         # with server running
```
Make an admin: `node -e "const d=require('./server/db');d.prepare(\"UPDATE users SET role='admin' WHERE email=?\").run('you@example.com')"`

### Known limits / notes
- Visual layout not yet checked in a real browser on phone + desktop – please look and report issues
- No rate limiting / email verification / password reset yet (Phase 2+ before public launch)
- Token is stored in localStorage; move to httpOnly cookies before production
- Hindi wording is simple but should be reviewed by a native speaker

## Phase 2 – COMPLETE: Citizen profile & registration form

### Flow
Register (name, email, password) → automatically opens the 6-step profile form → saved → Dashboard. Returning users resume at the first incomplete step; completed users can edit any step any time (Dashboard → *Edit my profile*).

### The 6 steps (all 29 requested items covered)
1. **Personal** – name, date of birth (age auto-calculated and shown), gender, marital status, disability (type + % only if "yes")
2. **Location** – state/UT (36), district (36-district dropdown for Maharashtra, free text elsewhere), taluka, village/city, rural/urban, Maharashtra domicile (Yes / No / Not sure)
3. **Category** – General, SC, ST, OBC, VJNT, SBC, SEBC, EWS, Other; VJNT group (A/B/C/D) required for VJNT; optional sub-caste; caste certificate, caste validity and Non-Creamy Layer questions shown only where relevant
4. **Income & Family** – annual family income, monthly personal income, family members, BPL, ration card category
5. **Work & Education** – occupation, highest education; course / year / government-or-private college (if studying); farmer land details (if farmer / agri-labourer); business details (if running a business)
6. **Documents** – tick-box availability of 15 documents (we never ask for numbers)

Progress indicator (numbered stepper + progress bar), inline accessible errors, dropdowns throughout, EN/हिन्दी for every label, option, hint and error, mobile layout (single column, compact stepper).
**Privacy:** no Aadhaar number, OTP, PAN number or bank details are collected – enforced by a test.

### How it is built
| File | Role |
|---|---|
| `public/js/profile-schema.js` | **Single source of truth**: fields, options (EN+HI), conditional rules, validation, age calculation. Used by BOTH browser and server |
| `public/js/profile.js` | Multi-step form UI |
| `server/profile.js` | `GET/PUT /api/profile` – partial (per-step) saves, strict validation, hidden conditional answers discarded, `profile_completed` computed |
| `server/db.js` | Auto-migrates `citizen_profiles` columns from the schema (verified on a real Phase 1 database – existing data kept) |
| `public/profile.html`, `scripts/gen-pages.js` | New page (generator updated) |
| Modified | `server/index.js` (2 routes, completion flag in `/auth/me`), `public/js/app.js` (register → profile, dashboard status), `public/js/i18n.js` (+32 strings), `public/css/styles.css` (form styles) |

To add or change a question later: edit **only** `profile-schema.js`; form, validation and database column follow automatically.

### Tests (all passing)
```
npm start
npm test            # Phase 1: 27 checks
npm run test:profile # Phase 2 API + schema: 40 checks (all steps, conditionals, edits, bad input, personas)
npm i --no-save jsdom && npm run test:ui   # full form walk-through in simulated browser: 36 checks
```

### Decisions to review
- Sub-caste is optional (many people do not know it); VJNT group is required.
- Maharashtra district names show both old and renamed names, e.g. "Chhatrapati Sambhajinagar (Aurangabad)". Please confirm the latest official names before launch.
- "Domicile" has a "Not sure" option so Phase 3 can show *needs verification* (yellow) instead of a wrong yes/no.
- Religion / minority status is **not** collected yet (needed for minority scholarships) – proposed for Phase 3 profile addendum.

### Known limits
- Layout checked by automated DOM tests only, **not visually on a real phone** – please open `/profile.html` on mobile and report anything odd.
- Same pre-launch security gaps as Phase 1 (rate limiting, email verification, password reset, httpOnly cookies).
- Hindi still needs native-speaker review.

## Phase 3 – Proposed (awaiting your go-ahead)
1. Admin screen to add/edit schemes (official source URL + last-verified date mandatory)
2. Rule-based eligibility engine using the saved profile → green / yellow / red with plain-language reasons
3. Small first batch (about 10–15) of schemes **verified from official portals**, to prove the engine end to end
4. Browse, search and filter on scheme pages; "Find My Schemes" results page
5. Profile addendum (religion/minority, etc.) if you want it
