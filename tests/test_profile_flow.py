import json
import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from apps.profiles import spec
from apps.profiles.models import CitizenProfile
from .helpers import ASHA, complete_profile, post_step, step_data

User = get_user_model()
pytestmark = pytest.mark.django_db


def profile_of(user): return CitizenProfile.objects.get(user=user)


# ---------------------------------------------------------------- the complete journey
def test_complete_registration_journey(client):
    r = client.post("/register/", {"full_name": "Asha Patil", "email": "asha@example.com", "password1": "Tr1cky-Horse-42", "password2": "Tr1cky-Horse-42", "consent": "on"})
    assert r.url == "/profile/step/1/"
    for n in range(1, 7):                                         # steps 1-6 redirect to the next step
        r = post_step(client, n)
        assert r.status_code == 302 and r.url == f"/profile/step/{n + 1}/", (n, getattr(r, "context", None) and r.context["form"].errors)
    r = post_step(client, 7)
    assert r.status_code == 302 and r.url == "/dashboard/"
    p = profile_of(User.objects.get())
    assert p.completed and p.completed_at and p.age >= 22
    assert (p.state, p.district, p.caste_category, p.annual_family_income, p.occupation) == ("Maharashtra", "Nashik", "obc", 250000, "student")
    assert str(p.score_value) == "78.50" and p.documents == ["aadhaar", "bank", "income"] and p.pincode == "422101"
    assert "Your profile is complete." in client.get("/dashboard/").content.decode()


def test_wizard_pages_show_progress_and_rules(citizen, client):
    body = client.get("/profile/step/1/").content.decode()
    assert body.count('class="n"') == 7 and 'aria-current="step"' in body and "Step 1 of 7" in body and 'role="progressbar"' in body
    assert 'data-show-if=' in body and 'id="age-out"' in body and "rules.js" in body and "profile_form.js" in body
    assert client.get("/profile/step/0/").status_code == 404 and client.get("/profile/step/8/").status_code == 404


def test_profile_start_resumes_at_first_incomplete_step(citizen, client):
    assert client.get("/profile/").url == "/profile/step/1/"
    for n in (1, 2): post_step(client, n)
    assert client.get("/profile/").url == "/profile/step/3/"
    complete_profile(client); assert client.get("/profile/").url == "/profile/step/1/"


def test_dashboard_tracks_step_completion(citizen, client):
    assert "0 of 7 steps complete" in client.get("/dashboard/").content.decode()
    post_step(client, 1); post_step(client, 2)
    assert "2 of 7 steps complete" in client.get("/dashboard/").content.decode()


# ---------------------------------------------------------------- conditional logic (server side)
def test_conditional_required_fields(citizen, client):
    r = post_step(client, 3, caste_category="vjnt")
    assert r.status_code == 200 and "vjnt_group" in r.context["form"].errors                      # VJNT group required for VJNT
    assert post_step(client, 3, caste_category="vjnt", vjnt_group="nt_b").status_code == 302
    r = post_step(client, 3, caste_category="general", caste_cert=None, caste_validity=None, ncl_cert=None)
    assert r.status_code == 302                                                                  # General: no certificate questions
    r = post_step(client, 3, caste_category="ews")
    assert r.status_code == 200 and "ews_cert" in r.context["form"].errors


def test_hidden_answers_are_discarded_not_kept_stale(citizen, client):
    complete_profile(client)
    assert profile_of(citizen).current_course == "B.Sc."
    assert post_step(client, 6, currently_studying="no").status_code == 302
    p = profile_of(citizen)
    assert p.current_course == "" and p.college_type == "" and p.hostel_status == "" and p.completed                  # cleared, still complete
    post_step(client, 1, is_disabled="yes", disability_type="visual", disability_percentage="60", udid_available="yes")
    post_step(client, 1, is_disabled="no")
    p = profile_of(citizen); assert p.disability_percentage is None and p.disability_type == "" and p.udid_available == ""


def test_changing_occupation_to_farmer_needs_land_details(citizen, client):
    complete_profile(client)
    r = post_step(client, 5, occupation="farmer")
    assert r.status_code == 200 and {"land_ownership", "farmer_registration"} <= set(r.context["form"].errors)
    r = post_step(client, 5, occupation="farmer", farmer_registration="yes", land_ownership="owner", land_acres="3.5", irrigation="irrigated")
    p = profile_of(citizen); assert r.status_code == 302 and p.completed and str(p.land_acres) == "3.50"
    post_step(client, 5, occupation="farmer", farmer_registration="yes", land_ownership="landless")
    assert profile_of(citizen).land_acres is None and profile_of(citizen).irrigation == ""


def test_business_and_other_occupation_blocks(citizen, client):
    r = post_step(client, 5, occupation="business_owner", owns_business="yes", business_type="trade", business_registration="udyam", business_years="3", business_employees="2", project_cost="500000", loan_required="200000")
    p = profile_of(citizen); assert r.status_code == 302 and p.business_type == "trade" and p.loan_required == 200000
    r = post_step(client, 5, occupation="business_owner", owns_business="yes", business_type="trade")
    assert r.status_code == 200 and {"business_registration", "business_years", "business_employees"} <= set(r.context["form"].errors)
    assert post_step(client, 5, occupation="construction_worker", owns_business=None).context["form"].errors.keys() == {"bocw_registered"}
    r = post_step(client, 5, occupation="unemployed", owns_business="no", skill_training="certified", employment_registered="yes", skills_text="welding")
    assert r.status_code == 302 and profile_of(citizen).skills_text == "welding"


def test_non_maharashtra_citizen_can_type_any_district(citizen, client):
    assert post_step(client, 2, state="Gujarat", district="Surat", maharashtra_domicile="no").status_code == 302
    assert profile_of(citizen).district == "Surat"


# ---------------------------------------------------------------- validation (server is the authority)
BAD = [
    (1, {"date_of_birth": "2999-01-01"}, "date_of_birth"), (1, {"date_of_birth": "1850-01-01"}, "date_of_birth"), (1, {"date_of_birth": "not-a-date"}, "date_of_birth"),
    (1, {"gender": "alien"}, "gender"), (1, {"full_name": ""}, "full_name"), (1, {"is_disabled": "yes", "disability_type": "visual", "disability_percentage": "150", "udid_available": "yes"}, "disability_percentage"),
    (1, {"is_disabled": "yes", "disability_type": "visual", "disability_percentage": "0", "udid_available": "yes"}, "disability_percentage"),
    (2, {"state": "Atlantis"}, "state"), (2, {"district": "Gotham"}, "district"), (2, {"pincode": "012345"}, "pincode"), (2, {"pincode": "42210"}, "pincode"), (2, {"pincode": "abcdef"}, "pincode"),
    (3, {"caste_category": "xyz"}, "caste_category"), (3, {"caste_cert": "maybe"}, "caste_cert"),
    (4, {"annual_family_income": "-5"}, "annual_family_income"), (4, {"annual_family_income": "abc"}, "annual_family_income"), (4, {"annual_family_income": "2000000000"}, "annual_family_income"),
    (4, {"family_members": "0"}, "family_members"), (4, {"family_members": "3", "dependents": "3"}, "dependents"), (4, {"ration_card": "pink"}, "ration_card"),
    (5, {"occupation": "astronaut"}, "occupation"),
    (6, {"score_type": "cgpa", "score_value": "15"}, "score_value"), (6, {"score_type": None, "score_value": "70"}, "score_type"), (6, {"score_type": "percentage", "score_value": "101"}, "score_value"),
    (6, {"academic_year": "9"}, "academic_year"),
    (7, {"documents": ["passport_of_the_moon"]}, "documents"),
]


@pytest.mark.parametrize("step,over,field", BAD)
def test_invalid_input_is_rejected_with_a_field_error(citizen, client, step, over, field):
    r = post_step(client, step, **over)
    assert r.status_code == 200 and field in r.context["form"].errors, r.context["form"].errors
    assert 'class="invalid-feedback d-block"' in r.content.decode() and "is-invalid" in r.content.decode()


def test_empty_required_step_shows_required_errors(citizen, client):
    r = client.post("/profile/step/2/", {})
    assert r.status_code == 200 and {"state", "district", "pincode", "area_type"} <= set(r.context["form"].errors)
    assert not profile_of(citizen).state


def test_hindi_error_messages(citizen, client):
    client.cookies["django_language"] = "hi"
    body = client.post("/profile/step/2/", {}).content.decode()
    assert "कृपया चिह्नित स्थानों को ठीक करें।" in body and "पिन कोड" in body


def test_wizard_pages_in_hindi(citizen, client):
    client.cookies["django_language"] = "hi"
    body = client.get("/profile/step/3/").content.decode()
    assert "चरण 3 / 7" in body and "जाति वर्ग" in body and "सामान्य / खुला" in body and "चुनें…" in body


def test_user_input_is_html_escaped(citizen, client):
    post_step(client, 3, sub_caste="<script>alert(1)</script>")
    body = client.get("/profile/step/3/").content.decode()
    assert "<script>alert(1)</script>" not in body and "&lt;script&gt;alert(1)&lt;/script&gt;" in body


def test_full_name_is_edited_through_step_1(citizen, client):
    post_step(client, 1, full_name="Asha P. Patil")
    citizen.refresh_from_db(); assert citizen.full_name == "Asha P. Patil"


def test_csrf_is_enforced_on_profile_steps(citizen):
    c = Client(enforce_csrf_checks=True); c.force_login(citizen)
    assert c.post("/profile/step/1/", step_data(1)).status_code == 403


# ---------------------------------------------------------------- editing later
def test_citizen_can_edit_profile_later(citizen, client):
    complete_profile(client)
    post_step(client, 4, annual_family_income="95000")
    p = profile_of(citizen); assert p.annual_family_income == 95000 and p.completed
    body = client.get("/profile/step/4/").content.decode()
    assert 'value="95000"' in body and "Edit your profile" in body


# ---------------------------------------------------------------- access control & privacy features
@pytest.mark.parametrize("url", ["/dashboard/", "/profile/", "/profile/step/1/", "/profile/export/", "/account/delete/"])
def test_anonymous_users_are_sent_to_login(client, url):
    r = client.get(url); assert r.status_code == 302 and r.url.startswith("/login/?next=")


def test_users_only_ever_see_their_own_data(db):
    a, b = Client(), Client()
    for c, mail in ((a, "a@example.com"), (b, "b@example.com")):
        u = User.objects.create_user(mail, "S3cure-pass!", full_name=mail); CitizenProfile.objects.create(user=u); c.force_login(u)
    complete_profile(a, village_city="Secretville")
    assert "Secretville" in a.get("/profile/export/").content.decode() and "Secretville" not in b.get("/profile/export/").content.decode()
    assert "Secretville" not in b.get("/profile/step/2/").content.decode()


def test_export_my_data(citizen, client):
    complete_profile(client)
    r = client.get("/profile/export/")
    d = json.loads(r.content)
    assert "attachment" in r["Content-Disposition"] and d["account"]["email"] == "asha@example.com" and d["profile"]["state"] == "Maharashtra"
    assert d["profile_completed"] is True and d["profile"]["documents"] == ["aadhaar", "bank", "income"] and "password" not in r.content.decode().lower()


def test_delete_account_requires_correct_password_and_removes_everything(citizen, client):
    complete_profile(client)
    r = client.post("/account/delete/", {"password": "wrong", "understand": "on"})
    assert r.status_code == 200 and User.objects.filter(pk=citizen.pk).exists()
    r = client.post("/account/delete/", {"password": "S3cure-pass!"})
    assert r.status_code == 200 and User.objects.filter(pk=citizen.pk).exists()                     # confirmation box missing
    r = client.post("/account/delete/", {"password": "S3cure-pass!", "understand": "on"})
    assert r.status_code == 302 and not User.objects.exists() and not CitizenProfile.objects.exists()
    assert client.get("/dashboard/").status_code == 302 and not client.login(username="asha@example.com", password="S3cure-pass!")


def test_privacy_page_states_what_is_never_collected(client):
    body = client.get("/privacy/").content.decode()
    assert "never ask for your Aadhaar number" in body and "delete" in body.lower()


def test_admin_cannot_edit_or_add_citizen_profiles(db, client):
    u = User.objects.create_superuser("root@example.com", "S3cure-pass!", full_name="Root"); client.force_login(u)
    assert client.get("/admin/profiles/citizenprofile/").status_code == 200 and client.get("/admin/profiles/citizenprofile/add/").status_code == 403
