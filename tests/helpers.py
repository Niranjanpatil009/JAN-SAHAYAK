"""Shared test data: a complete, valid citizen ('Asha', Maharashtra OBC student) posted step by step like the real form."""
from apps.profiles import spec

ASHA = dict(full_name="Asha Patil", date_of_birth="2003-05-14", gender="female", marital_status="single", is_disabled="no",
            state="Maharashtra", district="Nashik", taluka="Nashik", village_city="Nashik Road", pincode="422101", area_type="urban", maharashtra_domicile="yes",
            caste_category="obc", sub_caste="Mali", caste_cert="yes", caste_validity="applied", ncl_cert="yes",
            annual_family_income="250000", monthly_personal_income="0", income_source="labour", income_cert="yes", family_members="5", dependents="1", bpl="no", ration_card="apl_white",
            occupation="student", owns_business="no",
            education_level="hsc", currently_studying="yes", current_course="B.Sc.", institution_name="KTHM College", college_type="govt", academic_year="1",
            admission_status="confirmed", receiving_scholarship="no", hostel_status="day_scholar", score_type="percentage", score_value="78.5",
            shg_member="no", previous_benefits="no", documents=["aadhaar", "bank", "income"])


def step_data(step, **override):
    data = {k: v for k, v in ASHA.items() if spec.get(k).step == step - 1}
    data.update(override)
    return {k: v for k, v in data.items() if v is not None}


def post_step(client, step, **override):
    return client.post(f"/profile/step/{step}/", step_data(step, **override))


def complete_profile(client, **override):
    """Posts all 7 steps; overrides may touch any step. Returns the last response."""
    r = None
    for n in range(1, 8):
        r = post_step(client, n, **{k: v for k, v in override.items() if spec.get(k).step == n - 1})
    return r
