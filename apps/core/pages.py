"""Single list describing every site page. URLs, navigation, footer and tests are all generated from it."""
from dataclasses import dataclass
from django.utils.translation import gettext_lazy as _


@dataclass(frozen=True)
class Page:
    slug: str
    title: object            # lazy translated string
    phase: int               # roadmap phase in which the real feature arrives
    group: str               # main | category | account | info
    nav: object = None       # shorter label for the menu (defaults to title)
    template: str = "core/placeholder.html"

    @property
    def url_name(self):
        return self.slug.replace("-", "_")

    @property
    def label(self):
        return self.nav or self.title


PAGES = (
    Page("find-schemes", _("Find My Schemes"), 5, "main"),
    Page("schemes", _("All Government Schemes"), 6, "main", nav=_("Browse Schemes")),
    Page("student-schemes", _("Student Schemes"), 6, "category"),
    Page("business-loan-schemes", _("Business and Loan Schemes"), 6, "category"),
    Page("farmer-schemes", _("Farmer Schemes"), 6, "category"),
    Page("women-child-welfare", _("Women and Child Welfare"), 6, "category"),
    Page("employment-skills", _("Employment and Skill Development"), 6, "category"),
    Page("senior-citizen-schemes", _("Senior Citizen Schemes"), 6, "category"),
    Page("disability-social-welfare", _("Disability and Social Welfare"), 6, "category"),
    Page("ai-assistant", _("AI Scheme Assistant"), 7, "main", nav=_("AI Assistant")),
    Page("login", _("Login and Registration"), 3, "account", nav=_("Login / Register")),
    Page("dashboard", _("Citizen Dashboard"), 6, "account"),
    Page("admin-dashboard", _("Admin Dashboard"), 4, "account"),
    Page("about", _("About Jan Sahayak"), 2, "info", nav=_("About Us"), template="core/about.html"),
    Page("privacy", _("Privacy and Consent"), 3, "info", nav=_("Privacy"), template="core/privacy.html"),
    Page("contact", _("Contact and Help"), 10, "info"),
)
IMPLEMENTED = {"login", "dashboard", "find-schemes", "schemes", "student-schemes", "business-loan-schemes", "farmer-schemes", "women-child-welfare",
               "employment-skills", "senior-citizen-schemes", "disability-social-welfare"}      # served by accounts / profiles apps instead of the generic placeholder
SCHEME_DETAIL = Page("scheme-detail", _("Scheme Details"), 4, "main")   # title used by the scheme detail page

# (emoji, title, url_name) for the homepage category cards. Last three point to "all schemes" until Phase 6.
HOME_CATEGORIES = (
    ("🎓", _("Students and Education"), "student_schemes", ""), ("💼", _("Business and Entrepreneurship"), "business_loan_schemes", ""),
    ("🌾", _("Farmers and Agriculture"), "farmer_schemes", ""), ("👩‍👧", _("Women and Child Welfare"), "women_child_welfare", ""),
    ("🛠️", _("Unemployed Youth"), "employment_skills", ""), ("👴", _("Senior Citizens"), "senior_citizen_schemes", ""),
    ("♿", _("Disability Assistance"), "disability_social_welfare", ""), ("🏥", _("Healthcare"), "schemes", "category=healthcare"),
    ("🏠", _("Housing"), "schemes", "category=housing"), ("🤝", _("Social Security"), "schemes", "category=other-welfare"),
)
HOW_IT_WORKS = (_("Create Your Profile"), _("Enter Your Details"), _("Check Your Eligibility"),
                _("Discover Matching Schemes"), _("Apply Through Official Websites"))
OFFICIAL_SOURCES = ("https://www.myscheme.gov.in/", "https://www.india.gov.in/", "https://mahadbt.maharashtra.gov.in/",
                    "https://mahadbt2.maharashtra.gov.in/", "https://gr.maharashtra.gov.in/",
                    "https://scholarships.gov.in/", "https://www.maharashtra.gov.in/")
