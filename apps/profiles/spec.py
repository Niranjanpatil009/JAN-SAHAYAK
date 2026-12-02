"""
THE SINGLE SOURCE OF TRUTH for the citizen profile.

Every question (label, options, required?, when is it shown?) is declared here once. Three things are derived from it:
  * models.py   -> database choices            * forms.py -> the HTML forms and server-side validation
  * rules.js    -> the same show/hide rules in the browser (tests prove Python and JavaScript agree)
Conditional visibility uses small JSON-serialisable *rules* (not Python lambdas) so the browser can evaluate them too.
Privacy by design: we only ever ask whether a document EXISTS - never Aadhaar / bank numbers, OTPs or passwords.
"""
from dataclasses import dataclass
from datetime import date
from django.utils.translation import gettext_lazy as _

# ---------------------------------------------------------------- rules (JSON-friendly)
def is_(f, v): return {"f": f, "op": "eq", "v": v}
def not_(f, v): return {"f": f, "op": "ne", "v": v}
def in_(f, *vs): return {"f": f, "op": "in", "v": list(vs)}
def all_(*rs): return {"all": list(rs)}
def any_(*rs): return {"any": list(rs)}

def evaluate(rule, values):
    """True if `rule` holds for `values` (dict). Missing values behave like empty strings. Mirrors static/js/rules.js."""
    if not rule: return True
    if "all" in rule: return all(evaluate(r, values) for r in rule["all"])
    if "any" in rule: return any(evaluate(r, values) for r in rule["any"])
    x = values.get(rule["f"]); x = "" if x is None else str(x)
    return {"eq": x == rule.get("v"), "ne": x != rule.get("v"), "in": x in rule.get("v", [])}[rule["op"]]

# ---------------------------------------------------------------- field model
@dataclass(frozen=True)
class Field:
    key: str
    label: object
    kind: str                   # select | text | number | decimal | date | checks
    step: int                   # 0-based index into STEPS
    required: bool = False
    show: dict = None           # rule; None = always shown
    options: tuple = ()         # ((value, lazy label), ...)
    help: object = ""
    min: float = None
    max: float = None
    max_length: int = 100
    money: bool = False
    storage: str = "model"      # "user" = lives on the User table (full_name)


STEPS = (("personal", _("Personal")), ("location", _("Location")), ("category", _("Category")), ("income", _("Income & Family")),
         ("work", _("Occupation")), ("education", _("Education")), ("more", _("More about you")))

YN = (("yes", _("Yes")), ("no", _("No")))
YNU = YN + (("unsure", _("Not sure")),)
CERT = (("yes", _("Yes, I have it")), ("applied", _("Applied, not received yet")), ("no", _("No")))
CASTE_DOCS = ("sc", "st", "obc", "vjnt", "sbc", "sebc")
FARM = in_("occupation", "farmer", "agri_labour")
STUDY = is_("currently_studying", "yes")
BIZ = in_("owns_business", "yes", "planning")
UNEMP = is_("occupation", "unemployed")
DISABLED = is_("is_disabled", "yes")
LEVELS = ("below_10", "ssc", "hsc", "iti", "diploma", "graduate", "postgraduate", "doctorate")

STATES = (("Andhra Pradesh", _("Andhra Pradesh")), ("Arunachal Pradesh", _("Arunachal Pradesh")), ("Assam", _("Assam")), ("Bihar", _("Bihar")),
 ("Chhattisgarh", _("Chhattisgarh")), ("Goa", _("Goa")), ("Gujarat", _("Gujarat")), ("Haryana", _("Haryana")), ("Himachal Pradesh", _("Himachal Pradesh")),
 ("Jharkhand", _("Jharkhand")), ("Karnataka", _("Karnataka")), ("Kerala", _("Kerala")), ("Madhya Pradesh", _("Madhya Pradesh")), ("Maharashtra", _("Maharashtra")),
 ("Manipur", _("Manipur")), ("Meghalaya", _("Meghalaya")), ("Mizoram", _("Mizoram")), ("Nagaland", _("Nagaland")), ("Odisha", _("Odisha")), ("Punjab", _("Punjab")),
 ("Rajasthan", _("Rajasthan")), ("Sikkim", _("Sikkim")), ("Tamil Nadu", _("Tamil Nadu")), ("Telangana", _("Telangana")), ("Tripura", _("Tripura")),
 ("Uttar Pradesh", _("Uttar Pradesh")), ("Uttarakhand", _("Uttarakhand")), ("West Bengal", _("West Bengal")),
 ("Andaman and Nicobar Islands", _("Andaman and Nicobar Islands")), ("Chandigarh", _("Chandigarh")),
 ("Dadra and Nagar Haveli and Daman and Diu", _("Dadra and Nagar Haveli and Daman and Diu")), ("Delhi", _("Delhi")),
 ("Jammu and Kashmir", _("Jammu and Kashmir")), ("Ladakh", _("Ladakh")), ("Lakshadweep", _("Lakshadweep")), ("Puducherry", _("Puducherry")))
MH_DISTRICTS = (("Ahilyanagar (Ahmednagar)", _("Ahilyanagar (Ahmednagar)")), ("Akola", _("Akola")), ("Amravati", _("Amravati")),
 ("Chhatrapati Sambhajinagar (Aurangabad)", _("Chhatrapati Sambhajinagar (Aurangabad)")), ("Beed", _("Beed")), ("Bhandara", _("Bhandara")), ("Buldhana", _("Buldhana")),
 ("Chandrapur", _("Chandrapur")), ("Dhule", _("Dhule")), ("Gadchiroli", _("Gadchiroli")), ("Gondia", _("Gondia")), ("Hingoli", _("Hingoli")), ("Jalgaon", _("Jalgaon")),
 ("Jalna", _("Jalna")), ("Kolhapur", _("Kolhapur")), ("Latur", _("Latur")), ("Mumbai City", _("Mumbai City")), ("Mumbai Suburban", _("Mumbai Suburban")),
 ("Nagpur", _("Nagpur")), ("Nanded", _("Nanded")), ("Nandurbar", _("Nandurbar")), ("Nashik", _("Nashik")), ("Dharashiv (Osmanabad)", _("Dharashiv (Osmanabad)")),
 ("Palghar", _("Palghar")), ("Parbhani", _("Parbhani")), ("Pune", _("Pune")), ("Raigad", _("Raigad")), ("Ratnagiri", _("Ratnagiri")), ("Sangli", _("Sangli")),
 ("Satara", _("Satara")), ("Sindhudurg", _("Sindhudurg")), ("Solapur", _("Solapur")), ("Thane", _("Thane")), ("Wardha", _("Wardha")), ("Washim", _("Washim")),
 ("Yavatmal", _("Yavatmal")))
DOCUMENTS = (("aadhaar", _("Aadhaar card")), ("pan", _("PAN card")), ("voter", _("Voter ID")), ("bank", _("Bank account (passbook)")), ("ration", _("Ration card")),
 ("domicile", _("Domicile certificate")), ("income", _("Income certificate")), ("ews_cert", _("EWS certificate")), ("age_proof", _("Birth certificate / age proof")),
 ("school_cert", _("School leaving certificate / marksheets")), ("photo", _("Passport-size photo")), ("disability_cert", _("Disability certificate / UDID card")),
 ("land_record", _("7/12 extract / land record")), ("udyam_cert", _("Udyam / business registration")), ("eshram", _("e-Shram card")))

def F(*a, **k): return Field(*a, **k)

FIELDS = (
 # ---- 0 Personal
 F("full_name", _("Full name"), "text", 0, True, storage="user"),
 F("date_of_birth", _("Date of birth"), "date", 0, True),
 F("gender", _("Gender"), "select", 0, True, options=(("male", _("Male")), ("female", _("Female")), ("other", _("Other")))),
 F("marital_status", _("Marital status"), "select", 0, True, options=(("single", _("Single")), ("married", _("Married")), ("widowed", _("Widowed")), ("divorced", _("Divorced")), ("separated", _("Separated / deserted")))),
 F("is_disabled", _("Do you have a disability?"), "select", 0, True, options=YN),
 F("disability_type", _("Type of disability"), "select", 0, True, DISABLED, options=(("visual", _("Visual impairment")), ("hearing", _("Hearing impairment")), ("locomotor", _("Locomotor disability")), ("intellectual", _("Intellectual disability")), ("mental", _("Mental illness")), ("multiple", _("Multiple disabilities")), ("other", _("Other")))),
 F("disability_percentage", _("Disability percentage"), "number", 0, True, DISABLED, help=_("As written on your disability certificate (1–100)."), min=1, max=100),
 F("udid_available", _("Do you have a disability certificate / UDID card?"), "select", 0, True, DISABLED, options=CERT),
 # ---- 1 Location
 F("state", _("State / Union Territory"), "select", 1, True, options=STATES),
 F("district", _("District"), "text", 1, True, max_length=60),
 F("taluka", _("Taluka / Tehsil"), "text", 1, True, max_length=60),
 F("village_city", _("Village / City / Town"), "text", 1, True, max_length=80),
 F("pincode", _("PIN code"), "text", 1, True, help=_("6-digit postal code."), max_length=6),
 F("area_type", _("Do you live in a rural or urban area?"), "select", 1, True, options=(("rural", _("Rural")), ("urban", _("Urban")))),
 F("maharashtra_domicile", _("Are you a domicile of Maharashtra?"), "select", 1, True, options=YNU, help=_("Schemes define domicile differently. Choose \"Not sure\" if you are unsure.")),
 # ---- 2 Category
 F("caste_category", _("Caste category"), "select", 2, True, options=(("general", _("General / Open")), ("sc", _("SC (Scheduled Caste)")), ("st", _("ST (Scheduled Tribe)")), ("obc", _("OBC (Other Backward Class)")), ("vjnt", _("VJNT (Vimukta Jati / Nomadic Tribes)")), ("sbc", _("SBC (Special Backward Class)")), ("sebc", _("SEBC (Socially & Educationally Backward Class)")), ("ews", _("EWS (Economically Weaker Section)")), ("other", _("Other / prefer not to say")))),
 F("vjnt_group", _("VJNT group"), "select", 2, True, is_("caste_category", "vjnt"), options=(("vj_a", _("VJ (A)")), ("nt_b", _("NT (B)")), ("nt_c", _("NT (C)")), ("nt_d", _("NT (D)")), ("unsure", _("Not sure")))),
 F("sub_caste", _("Sub-caste (optional)"), "text", 2, False, in_("caste_category", *CASTE_DOCS), help=_("Write it exactly as on your caste certificate, if you have one."), max_length=80),
 F("minority_community", _("Religious minority community (optional)"), "select", 2, False, help=_("Some scholarships are meant for notified minority communities. Leave blank if you prefer not to say."), options=(("none", _("Not a minority community")), ("muslim", _("Muslim")), ("christian", _("Christian")), ("sikh", _("Sikh")), ("buddhist", _("Buddhist")), ("jain", _("Jain")), ("parsi", _("Parsi (Zoroastrian)")))),
 F("caste_cert", _("Do you have a Caste Certificate?"), "select", 2, True, in_("caste_category", *CASTE_DOCS), options=CERT),
 F("caste_validity", _("Do you have a Caste Validity Certificate?"), "select", 2, True, in_("caste_category", *CASTE_DOCS), options=CERT),
 F("ncl_cert", _("Do you have a Non-Creamy Layer Certificate?"), "select", 2, True, in_("caste_category", "obc", "vjnt", "sbc", "sebc"), options=CERT),
 F("ews_cert", _("Do you have an EWS Certificate?"), "select", 2, True, is_("caste_category", "ews"), options=CERT),
 # ---- 3 Income & family
 F("annual_family_income", _("Annual family income (₹)"), "number", 3, True, help=_("Total yearly income of all family members, in rupees."), min=0, max=10**9, money=True),
 F("monthly_personal_income", _("Your monthly personal income (₹)"), "number", 3, False, help=_("Enter 0 if you have no income."), min=0, max=10**8, money=True),
 F("income_source", _("Main source of income"), "select", 3, True, options=(("agriculture", _("Agriculture")), ("labour", _("Wages / labour")), ("salary", _("Salary")), ("business", _("Business / self-employment")), ("pension", _("Pension")), ("other", _("Other")), ("none", _("No income")))),
 F("income_cert", _("Do you have an Income Certificate?"), "select", 3, True, options=CERT),
 F("family_members", _("Number of family members"), "number", 3, True, min=1, max=30),
 F("dependents", _("Number of dependents"), "number", 3, True, help=_("Family members who depend on you financially."), min=0, max=30),
 F("bpl", _("Is your family Below Poverty Line (BPL)?"), "select", 3, True, options=YNU),
 F("ration_card", _("Ration card category"), "select", 3, True, help=_("Choose as printed on your ration card."), options=(("none", _("No ration card")), ("aay", _("Antyodaya (AAY)")), ("phh", _("Priority Household (PHH) / BPL")), ("apl_saffron", _("APL – Saffron")), ("apl_white", _("APL – White")), ("unsure", _("Not sure")))),
 # ---- 4 Occupation (+ farmer / business / construction / unemployed blocks)
 F("occupation", _("Occupation"), "select", 4, True, options=(("student", _("Student")), ("farmer", _("Farmer")), ("agri_labour", _("Agricultural labourer")), ("unemployed", _("Unemployed / job seeker")), ("business_owner", _("Business owner")), ("self_employed", _("Self-employed")), ("private_job", _("Private sector employee")), ("govt_job", _("Government employee")), ("daily_wage", _("Daily wage worker")), ("homemaker", _("Homemaker")), ("construction_worker", _("Construction worker")), ("artisan", _("Artisan / craftsperson")), ("senior_citizen", _("Senior citizen")), ("pensioner", _("Pensioner")), ("other", _("Other")))),
 F("land_ownership", _("Agricultural land"), "select", 4, True, FARM, options=(("owner", _("I own land")), ("tenant", _("Tenant / leased land")), ("sharecropper", _("Sharecropper")), ("landless", _("No land (landless)")))),
 F("land_acres", _("Land area (acres)"), "decimal", 4, True, all_(FARM, in_("land_ownership", "owner", "tenant", "sharecropper")), help=_("1 hectare ≈ 2.47 acres. 1 acre = 40 guntha."), min=0.01, max=10000),
 F("irrigation", _("Irrigation"), "select", 4, True, all_(FARM, in_("land_ownership", "owner", "tenant", "sharecropper")), options=(("irrigated", _("Irrigated")), ("rainfed", _("Rain-fed")), ("both", _("Both")))),
 F("farmer_registration", _("Do you have an official farmer registration / farmer ID?"), "select", 4, True, is_("occupation", "farmer"), options=CERT),
 F("owns_business", _("Do you run a business?"), "select", 4, True, in_("occupation", "business_owner", "self_employed", "artisan", "unemployed", "student", "farmer", "homemaker", "other"), options=(("yes", _("Yes, I run a business")), ("planning", _("Planning to start one")), ("no", _("No")))),
 F("business_type", _("Type of business (current or planned)"), "select", 4, True, BIZ, options=(("manufacturing", _("Manufacturing")), ("trade", _("Trade / shop")), ("services", _("Services")), ("agri_allied", _("Agriculture-allied (dairy, poultry…)")), ("food", _("Food / hospitality")), ("other", _("Other")))),
 F("business_registration", _("Business registration"), "select", 4, True, is_("owns_business", "yes"), options=(("udyam", _("Udyam registered")), ("gst", _("GST only")), ("shop_act", _("Shop Act / local licence")), ("none", _("Not registered")))),
 F("business_years", _("Years in business"), "number", 4, True, is_("owns_business", "yes"), min=0, max=100),
 F("business_employees", _("Number of employees"), "number", 4, True, is_("owns_business", "yes"), help=_("Enter 0 if you work alone."), min=0, max=100000),
 F("project_cost", _("Estimated project cost (₹, optional)"), "number", 4, False, BIZ, min=0, max=10**10, money=True),
 F("loan_required", _("Loan amount you need (₹, optional)"), "number", 4, False, BIZ, min=0, max=10**10, money=True),
 F("bocw_registered", _("Are you registered as a construction worker with the state welfare board?"), "select", 4, True, is_("occupation", "construction_worker"), options=CERT),
 F("skill_training", _("Skill training"), "select", 4, True, UNEMP, options=(("none", _("No formal training")), ("training", _("Currently in training")), ("certified", _("Completed certified training")))),
 F("employment_registered", _("Registered on an official employment portal / exchange?"), "select", 4, True, UNEMP, options=YN),
 F("skills_text", _("Your skills (optional)"), "text", 4, False, UNEMP, help=_("For example: tailoring, welding, computer basics."), max_length=150),
 # ---- 5 Education
 F("education_level", _("Highest education completed"), "select", 5, True, options=(("none", _("No formal education")), ("below_10", _("Below 10th")), ("ssc", _("10th pass (SSC)")), ("hsc", _("12th pass (HSC)")), ("iti", _("ITI / certificate course")), ("diploma", _("Diploma")), ("graduate", _("Graduate (Bachelor’s)")), ("postgraduate", _("Postgraduate (Master’s)")), ("doctorate", _("Doctorate (PhD)")))),
 F("currently_studying", _("Are you currently studying?"), "select", 5, True, options=YN),
 F("current_course", _("Current course / class"), "text", 5, True, STUDY, help=_("For example: 11th Science, B.Sc., ITI Electrician, MBA.")),
 F("course_stream", _("Stream / specialisation (optional)"), "text", 5, False, STUDY),
 F("institution_name", _("Name of college / institution"), "text", 5, True, STUDY),
 F("college_type", _("Type of college / institution"), "select", 5, True, STUDY, options=(("govt", _("Government")), ("govt_aided", _("Government-aided")), ("private", _("Private (unaided)")), ("university", _("University department / deemed")), ("other", _("Other")))),
 F("academic_year", _("Current year of study"), "select", 5, True, STUDY, options=(("1", _("1st year")), ("2", _("2nd year")), ("3", _("3rd year")), ("4", _("4th year")), ("5", _("5th year")), ("6", _("6th year or above")))),
 F("admission_status", _("Admission status"), "select", 5, True, STUDY, options=(("confirmed", _("Admission confirmed")), ("applied", _("Applied, result awaited")), ("not_yet", _("Not yet applied")))),
 F("receiving_scholarship", _("Are you currently receiving a scholarship?"), "select", 5, True, STUDY, options=YN),
 F("hostel_status", _("Hostel status"), "select", 5, True, STUDY, options=(("hostel", _("Staying in a hostel")), ("day_scholar", _("Day scholar (living at home)")), ("rented", _("Staying in a rented room / PG")))),
 F("score_type", _("Last exam result type (optional)"), "select", 5, False, in_("education_level", *LEVELS), options=(("percentage", _("Percentage")), ("cgpa", _("CGPA (out of 10)")))),
 F("score_value", _("Last exam result (optional)"), "decimal", 5, False, in_("education_level", *LEVELS), min=0, max=100),
 # ---- 6 More about you
 F("shg_member", _("Are you a member of a Self Help Group (SHG)?"), "select", 6, True, options=YN),
 F("previous_benefits", _("Have you received any government scheme benefit before?"), "select", 6, True, options=YN),
 F("previous_benefits_details", _("Which scheme(s)? (optional)"), "text", 6, False, is_("previous_benefits", "yes"), max_length=200),
 F("documents", _("Documents I currently have"), "checks", 6, False, help=_("Tick what you have. We only ask whether you have a document, never its number."), options=DOCUMENTS),
)
BY_KEY = {f.key: f for f in FIELDS}
MH_VALUES = {v for v, _l in MH_DISTRICTS}
PIN_REGEX = r"^[1-9][0-9]{5}$"

def get(key): return BY_KEY[key]
def fields_for_step(i): return [f for f in FIELDS if f.step == i]
def visible(field, values): return evaluate(field.show, values)
def is_empty(v): return v is None or v == "" or v == [] or v == ()

def age_from_dob(dob, today=None):
    if not dob: return None
    today = today or date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

def missing_required(values):
    """Keys of required fields that are visible but empty."""
    return [f.key for f in FIELDS if f.required and visible(f, values) and is_empty(values.get(f.key))]

def step_complete(values):
    miss = set(missing_required(values))
    return [not any(f.key in miss for f in fields_for_step(i)) for i in range(len(STEPS))]
