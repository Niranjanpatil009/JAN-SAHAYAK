// Loads real Django-rendered wizard pages in jsdom, runs rules.js + profile_form.js, and checks the show/hide behaviour.
const { JSDOM } = require("jsdom"); const fs = require("fs"), path = require("path");
const dir = process.argv[2], root = path.resolve(__dirname, "../..");
const rules = fs.readFileSync(path.join(root, "static/js/rules.js"), "utf8"), script = fs.readFileSync(path.join(root, "static/js/profile_form.js"), "utf8");
const failures = []; let checks = 0;
const ok = (name, cond) => { checks++; if (!cond) failures.push(name); };
function page(n) {
  const dom = new JSDOM(fs.readFileSync(path.join(dir, `step${n}.html`), "utf8"), { runScripts: "outside-only" });
  dom.window.eval(rules); dom.window.eval(script); dom.window.document.dispatchEvent(new dom.window.Event("DOMContentLoaded"));
  const d = dom.window.document, f = d.getElementById("profile-form");
  const wrap = k => d.querySelector(`[data-field="${k}"]`), shown = k => !wrap(k).classList.contains("d-none");
  const live = k => !f.elements[k].disabled;
  const set = (k, v) => { const el = f.elements[k]; el.value = v; el.dispatchEvent(new dom.window.Event("change", { bubbles: true })); };
  return { d, f, shown, live, set };
}
let p = page(1);
ok("step1: disability fields hidden at first", !p.shown("disability_type") && !p.shown("disability_percentage") && !p.live("disability_type"));
p.set("is_disabled", "yes"); ok("step1: 'yes' reveals + enables disability fields", p.shown("disability_type") && p.shown("disability_percentage") && p.shown("udid_available") && p.live("disability_percentage"));
p.set("is_disabled", "no"); ok("step1: 'no' hides + disables them again", !p.shown("disability_type") && !p.live("udid_available"));
p.set("date_of_birth", "2000-01-01"); const y = new Date().getFullYear() - 2000 - ((new Date().getMonth() + 1 === 1 && new Date().getDate() < 1) ? 1 : 0);
ok("step1: age shown live (" + y + ")", p.d.getElementById("age-out").textContent.includes(String(y)) && p.d.getElementById("age-out").textContent.startsWith("Your age"));
p.set("date_of_birth", ""); ok("step1: age cleared when DOB cleared", p.d.getElementById("age-out").textContent === "");

p = page(2);
ok("step2: no district suggestions before a state is chosen", !p.f.elements.district.hasAttribute("list"));
p.set("state", "Maharashtra"); ok("step2: Maharashtra -> district gets the 36-district list", p.f.elements.district.getAttribute("list") === "mh-districts" && p.d.querySelectorAll("#mh-districts option").length === 36);
p.f.elements.district.value = "Nashik"; p.set("state", "Gujarat"); ok("step2: other state -> list removed and district cleared", !p.f.elements.district.hasAttribute("list") && p.f.elements.district.value === "");

p = page(3);
ok("step3: nothing conditional visible initially", ["vjnt_group", "sub_caste", "caste_cert", "caste_validity", "ncl_cert", "ews_cert"].every(k => !p.shown(k)));
p.set("caste_category", "vjnt"); ok("step3: VJNT shows group, sub-caste, 3 certificates (not EWS)", ["vjnt_group", "sub_caste", "caste_cert", "caste_validity", "ncl_cert"].every(k => p.shown(k)) && !p.shown("ews_cert"));
p.set("caste_category", "general"); ok("step3: General hides everything again", ["vjnt_group", "sub_caste", "caste_cert", "caste_validity", "ncl_cert", "ews_cert"].every(k => !p.shown(k)));
p.set("caste_category", "ews"); ok("step3: EWS shows only EWS certificate", p.shown("ews_cert") && !p.shown("caste_cert") && !p.shown("ncl_cert"));
p.set("caste_category", "obc"); ok("step3: OBC shows NCL, not VJNT group", p.shown("ncl_cert") && !p.shown("vjnt_group"));

p = page(5);
ok("step5: only occupation visible initially", !p.shown("land_ownership") && !p.shown("owns_business") && !p.shown("bocw_registered") && !p.shown("skill_training"));
p.set("occupation", "farmer"); ok("step5: farmer -> land + registration + business question", p.shown("land_ownership") && p.shown("farmer_registration") && p.shown("owns_business") && !p.shown("land_acres"));
p.set("land_ownership", "owner"); ok("step5: owner -> acres + irrigation", p.shown("land_acres") && p.shown("irrigation") && p.live("land_acres"));
p.set("land_ownership", "landless"); ok("step5: landless -> acres hidden + disabled", !p.shown("land_acres") && !p.live("land_acres"));
p.set("occupation", "construction_worker"); ok("step5: construction worker -> welfare-board question; farm fields hidden and disabled (cascade)", p.shown("bocw_registered") && !p.shown("land_ownership") && !p.live("land_ownership") && !p.shown("land_acres") && !p.shown("owns_business"));
p.set("occupation", "unemployed"); ok("step5: unemployed -> training, portal, skills", ["skill_training", "employment_registered", "skills_text", "owns_business"].every(k => p.shown(k)));
p.set("owns_business", "planning"); ok("step5: planning a business -> type, cost, loan (not years/employees)", ["business_type", "project_cost", "loan_required"].every(k => p.shown(k)) && !p.shown("business_years") && !p.shown("business_registration"));
p.set("owns_business", "yes"); ok("step5: running a business -> all business fields", ["business_type", "business_registration", "business_years", "business_employees", "project_cost", "loan_required"].every(k => p.shown(k)));
p.set("owns_business", "no"); ok("step5: no business -> all business fields hidden", ["business_type", "business_registration", "business_years", "project_cost"].every(k => !p.shown(k)));

p = page(6);
ok("step6: study fields hidden initially", !p.shown("current_course") && !p.shown("hostel_status") && !p.shown("score_type"));
p.set("currently_studying", "yes"); ok("step6: studying -> 8 institution fields", ["current_course", "course_stream", "institution_name", "college_type", "academic_year", "admission_status", "receiving_scholarship", "hostel_status"].every(k => p.shown(k)));
p.set("education_level", "graduate"); ok("step6: result fields appear for a qualification", p.shown("score_type") && p.shown("score_value"));
p.set("education_level", "none"); ok("step6: ...but not for 'no formal education'", !p.shown("score_type"));
p.set("currently_studying", "no"); ok("step6: not studying -> hidden + disabled", !p.shown("current_course") && !p.live("institution_name"));

p = page(7);
ok("step7: previous-benefit details only when 'yes'", !p.shown("previous_benefits_details") && (p.set("previous_benefits", "yes"), p.shown("previous_benefits_details")));
console.log(JSON.stringify({ checks, failures }));
