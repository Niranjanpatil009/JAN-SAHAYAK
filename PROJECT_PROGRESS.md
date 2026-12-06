# JAN SAHAYAK – Project Progress
*Government Schemes, Reaching Every Citizen.*  ·  Goal: a Python + AI portfolio project (Django · eligibility engine · LLM + RAG)

## Roadmap status
| # | Phase | Status |
|---|---|---|
| 1 | Inspect existing project, architecture report | ✅ done |
| 2 | **Django project setup, database config, basic bilingual website** | ✅ **done (this update)** |
| 3 | **Accounts + full multi-step citizen profile** | ✅ **done (this update)** |
| 4 | **Scheme database, verification workflow, admin panel, first 9 schemes, read-only API** | ✅ **done (this update)** |
| 5 | **Pure-Python eligibility engine (GREEN / YELLOW / RED) + Find My Schemes** | ✅ **done (this update)** |
| 6 | Search, filters, richer dashboard, printable/downloadable report | ⏳ next |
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

## Phase 4 – COMPLETE: Scheme database, workflow, admin, API
**Models (all 8 requested):** `GovernmentScheme`, `GovernmentDepartment`, `SchemeCategory` (11 categories, EN+HI, via data migration), `SchemeEligibilityRule`, `SchemeDocument`, `OfficialSchemeSource`, `SchemeUpdate`, `SchemeVerificationHistory` (append-only audit trail). Covers Central + all States/UTs (state values identical to the citizen profile so Phase 5 can compare them). See `docs/PHASE4_LEARNING.md` for the relationship diagram.

**Workflow:** Draft → Verification Pending → Verified → Published → Closed/Archived via `workflow.transition()`: legal paths only, permission per step, a verification **checklist** (sources, official URL, all rules verified…), optional maker–checker (`SCHEME_MAKER_CHECKER`), atomic transaction, audit row. Editing a verified/published scheme sends it back to *Verification Pending* automatically.

**Admin:** inlines for sources / rules / documents / updates / history; status is read-only; bulk actions (submit, verify, publish, close, archive, restore); roles **Scheme Editors** (write) and **Scheme Reviewers** (verify + publish) created automatically; only superusers can delete; history is read-only; official-URL-only validation on every link.

**Citizens:** `/schemes/` + 7 category pages + detail pages replace the placeholders: ✓ confirmed schemes first, then ⚠ *Verification Pending* ones with a prominent warning; draft / verified-unpublished / archived give 404. Hindi shows where available, else English with a notice. Sources, dates read and official links are shown.

**API:** `/api/schemes/`, `/api/schemes/<slug>/`, `/api/categories/` — read-only, paginated, throttled, `?lang=hi`; filters state, level, category, q, plus *narrowing* filters age, income, occupation, education, gender, caste_category (they hide a scheme only when a **verified mandatory** rule rejects the value — not an eligibility decision). Published only by default; `include_unverified` / `include_closed` opt in and are flagged.

### The initial dataset (researched 2026-12-02; every fact paraphrased from the official source named on the scheme)
| Scheme | Status | Official basis read |
|---|---|---|
| PM-KISAN | ✅ Verified + published | PIB-hosted official FAQ (2021) + live portal (23rd instalment, Jun 2026) |
| PM Fasal Bima Yojana | ✅ Verified + published | PIB document, 29 Aug 2026 |
| PM Vishwakarma | ✅ Verified + published | PIB document, 16 Sep 2025 (runs to FY 2027-28) |
| PM MUDRA Yojana (incl. Tarun Plus ₹10-20 lakh) | ✅ Verified + published | PIB document, 8 Apr 2026 |
| PM-USP Central Sector Scholarship (NSP) | ✅ Verified + published | Dept. of Higher Education page + NSP guidelines/FAQ (read as excerpts) |
| Mukhyamantri Majhi Ladki Bahin | ⚠ Pending | Original GR (28 Jun 2024) read in full; 2025-26 changes (age 65? e-KYC removals) only in news; portal not openable |
| MahaDBT Rajarshi Shahu Maharaj fee scholarship | ⚠ Pending | Only third-party sites found; no official scheme page/GR |
| Annasaheb Patil Mahamandal programmes | ⚠ Pending | Only the corporation's existence/purpose confirmed (Mahaswayam); programme terms conflict across sites |
| AMRUT Maharashtra programmes | ⚠ Pending | Institution confirmed (founding GR 22 Aug 2019); each programme's eligibility unconfirmed |

Load it: `python manage.py seed_schemes --publish` (safe to repeat). Each scheme's *verification notes* say exactly what was and was not confirmed.

**Quality:** **282 automated tests** (283 with the optional browser-script test): models & relationships, URL/rule validation (incl. spoofed hosts), the full workflow, permissions for editor / reviewer / staff / citizen, admin actions and forged POSTs, public visibility of every status, API responses / filters / errors / read-only / pagination, dataset integrity (all URLs official; verified rules cited; pending never shown as confirmed), and all earlier registration + profile tests still pass. Live HTTP run on the dev server also done. **Bug found & fixed by tests:** `between` rules crashed the rule evaluator.

**Decisions to review**
- Verified schemes are **seeded as Verified and published only with `--publish`**: a human (you) should confirm before real use.
- Pending schemes are *visible with a warning* (not hidden) so citizens know they exist; the API hides them unless asked.
- Maker–checker is off by default (a single admin could never verify); turn it on when you have a second reviewer.
- PM-KISAN/MUDRA/Vishwakarma/PMFBY *application windows* were not confirmed, so `application_status` is "unknown" / "seasonal" rather than guessed.

**Known limits**
- Only 9 schemes: the database is a foundation, not a complete list (the site says so). More verified schemes (other NSP schemes, other states) are future data work.
- Several official PDFs/portals could not be opened (robots.txt, JavaScript pages) — noted per scheme; facts read via PIB or search excerpts are labelled as such.
- Hindi covers names/summaries of all 9 and all UI text; long descriptions are English with a fallback notice. Native-speaker review still needed.
- No email alerts for scheme updates yet; `SchemeUpdate` rows are stored and shown on detail pages.

**Docs:** `docs/PHASE4_LEARNING.md` · `README.md` (commands, roles, API).

## Phase 5 – COMPLETE: Eligibility engine
**Engine (`apps/eligibility/engine/`, pure Python, no Django — a test enforces it):** reads each scheme's conditions from the existing `SchemeEligibilityRule` rows (nothing hard-coded). Supports minimum / maximum / exact / multiple-value / range conditions, AND (separate rules) and **OR** (new `or_group` on rules), age from date of birth, family vs personal income (separate fields, never swapped), State/domicile, caste/category, gender, occupation, education, course/institution, marital status, disability, land, business, **certificates** (added as rule fields) and manual scheme-specific conditions.
**Decision:** RED = a *verified mandatory* condition fails · GREEN = ≥1 verified mandatory condition, all met, nothing left to confirm · YELLOW = everything else (missing, "Not sure", pending certificate, invalid data, manual check, unverified rule, no usable rules). Optional rules never change the status; documents never change the status; unverified rules never decide.

**Database:** new `EligibilityResult` (citizen profile × scheme): status, evaluated_at, matched / failed / missing / manual / unverified conditions, documents, English explanation, inputs-hash, engine version; one row per pair, updated in place. Recalculated automatically when a profile is saved (signal), when scheme rules change (stale-hash check), when the engine version changes, or on demand. Only **published** schemes are evaluated; unpublished ones disappear. State/UT schemes get a labelled *scope* condition (live in the State — or hold a Maharashtra domicile) derived from the scheme record.

**Website:** CHECK MY ELIGIBILITY → `/find-schemes/` (login required) → three groups with counts → `/find-schemes/<scheme>/` explanation (conditions met, not met, information still needed with links to the exact profile step, conditions you must confirm yourself, unverified conditions, documents, benefits, official application + guidelines links, "preliminary self-check — not government approval") → update profile → results recalculate; **Recalculate** button; dashboard shows the counts. English + हिन्दी throughout (581 catalog strings). Questions the profile does not show to a citizen are explained rather than linked.

**Quality:** **427 automated tests** (428 with the optional browser-script test): 56 pure-engine tests incl. a **1,728-case differential test against an independent oracle**; 32 database-integration tests (storage, staleness, signals, scope, OR groups, invalid data, categories); 28 web-flow tests; 20 scenario tests on the real seeded schemes; all earlier registration / login / profile / scheme / API tests still pass. Live HTTP run on the dev server done (register → profile → results → Hindi → edit profile → recalculate). Fake test schemes are labelled TEST DATA in the tests.
**Bugs found & fixed by tests:** API `?lang=hi` leaked its language to later code; wrong gettext "fuzzy" translations again (guard tests exist); a test-helper issue exposed that unverified *optional* rules must be ignored (engine refined).

**Decisions to review**
- **No real scheme can show GREEN today.** Every verified scheme has a manual condition (exclusion lists, trade membership, 80th percentile). Honest result: *Possibly eligible — confirm these conditions*. Option for Phase 6: let a citizen tick "I confirm" for self-checkable conditions (still labelled self-declared).
- State/UT scope is a derived rule; a Maharashtra domicile counts for Maharashtra schemes only.
- Certificates marked "applied, not received" are treated as *pending* (YELLOW) unless a scheme's rule accepts them.
- Results keep only the latest evaluation per citizen and scheme (no history yet).

**Known limits:** only 5 published schemes (4 more are Verification Pending and correctly excluded); real rules are limited to what the official sources confirmed; no API endpoint for results yet; no printable report yet.

**Docs:** `docs/PHASE5_LEARNING.md` (flow diagram, Python concepts, decisions, 8 interview questions) · `README.md`.

## Phase 6 – Proposed (awaiting your approval)
Scheme search and filters on the citizen side (by category / State / keyword, using the existing list pages and API), richer dashboard (saved schemes, **missing-documents checklist**, upcoming deadlines, new scheme updates), **printable / downloadable eligibility report (PDF)**, optional "I confirm" self-declarations for manual conditions, and a results API for later AI features. Then Phase 7 (LLM assistant — it may *explain* results but never decide them).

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
