from datetime import date
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from . import spec


# ---- helpers: labels, choices and limits all come from spec.py, so the database can never disagree with the forms
def ch(key, n=30):
    f = spec.get(key)
    return models.CharField(f.label, max_length=n, choices=f.options, blank=True)

def tx(key, **kw):
    f = spec.get(key)
    return models.CharField(f.label, max_length=f.max_length, blank=True, **kw)

def num(key):
    f = spec.get(key)
    cls = models.PositiveBigIntegerField if f.money else models.PositiveIntegerField
    return cls(f.label, null=True, blank=True, validators=[MinValueValidator(f.min), MaxValueValidator(f.max)])

def dec(key):
    f = spec.get(key)
    return models.DecimalField(f.label, max_digits=8, decimal_places=2, null=True, blank=True,
                               validators=[MinValueValidator(f.min), MaxValueValidator(f.max)])

def validate_birth_date(d):
    age = spec.age_from_dob(d)
    if age < 0: raise ValidationError(_("Date of birth cannot be in the future."), code="future")
    if age > 120: raise ValidationError(_("Please enter a valid date of birth."), code="too_old")


class CitizenProfile(models.Model):
    """One row per citizen. Deleting the User deletes this row too (on_delete=CASCADE) = 'delete my data'."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    # 0 Personal
    date_of_birth = models.DateField(spec.get("date_of_birth").label, null=True, blank=True, validators=[validate_birth_date])
    gender = ch("gender"); marital_status = ch("marital_status"); is_disabled = ch("is_disabled"); disability_type = ch("disability_type")
    disability_percentage = num("disability_percentage"); udid_available = ch("udid_available")
    # 1 Location
    state = ch("state", 50); district = tx("district"); taluka = tx("taluka"); village_city = tx("village_city")
    pincode = tx("pincode", validators=[RegexValidator(spec.PIN_REGEX, _("Enter a valid 6-digit PIN code."))])
    area_type = ch("area_type"); maharashtra_domicile = ch("maharashtra_domicile")
    # 2 Category
    caste_category = ch("caste_category"); vjnt_group = ch("vjnt_group"); sub_caste = tx("sub_caste"); minority_community = ch("minority_community")
    caste_cert = ch("caste_cert"); caste_validity = ch("caste_validity"); ncl_cert = ch("ncl_cert"); ews_cert = ch("ews_cert")
    # 3 Income & family
    annual_family_income = num("annual_family_income"); monthly_personal_income = num("monthly_personal_income")
    income_source = ch("income_source"); income_cert = ch("income_cert"); family_members = num("family_members"); dependents = num("dependents")
    bpl = ch("bpl"); ration_card = ch("ration_card")
    # 4 Occupation
    occupation = ch("occupation"); land_ownership = ch("land_ownership"); land_acres = dec("land_acres"); irrigation = ch("irrigation")
    farmer_registration = ch("farmer_registration"); owns_business = ch("owns_business"); business_type = ch("business_type")
    business_registration = ch("business_registration"); business_years = num("business_years"); business_employees = num("business_employees")
    project_cost = num("project_cost"); loan_required = num("loan_required"); bocw_registered = ch("bocw_registered")
    skill_training = ch("skill_training"); employment_registered = ch("employment_registered"); skills_text = tx("skills_text")
    # 5 Education
    education_level = ch("education_level"); currently_studying = ch("currently_studying"); current_course = tx("current_course")
    course_stream = tx("course_stream"); institution_name = tx("institution_name"); college_type = ch("college_type"); academic_year = ch("academic_year")
    admission_status = ch("admission_status"); receiving_scholarship = ch("receiving_scholarship"); hostel_status = ch("hostel_status")
    score_type = ch("score_type"); score_value = dec("score_value")
    # 6 More
    shg_member = ch("shg_member"); previous_benefits = ch("previous_benefits"); previous_benefits_details = tx("previous_benefits_details")
    documents = models.JSONField(spec.get("documents").label, default=list, blank=True)

    def __str__(self):
        return f"Profile of {self.user.email}"

    @property
    def age(self):
        return spec.age_from_dob(self.date_of_birth)

    def as_values(self):
        """Plain dict of every profile answer (also what the Phase 5 eligibility engine will read)."""
        v = {f.key: getattr(self, f.key) for f in spec.FIELDS if f.storage == "model"}
        v["full_name"] = self.user.full_name
        return v

    def step_status(self):
        return spec.step_complete(self.as_values())

    def refresh_completion(self):
        done = not spec.missing_required(self.as_values())
        if done and not self.completed_at: self.completed_at = timezone.now()
        if not done: self.completed_at = None
        self.completed = done
        self.save(update_fields=["completed", "completed_at", "updated_at"])
        return done
