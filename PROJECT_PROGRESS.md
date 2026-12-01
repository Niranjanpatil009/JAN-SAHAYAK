# JAN SAHAYAK – Project Progress
*Government Schemes, Reaching Every Citizen.*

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
