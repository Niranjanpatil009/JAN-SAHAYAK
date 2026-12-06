from django.db import migrations

CATEGORIES = [
    ("education-scholarships", "Education and Scholarships", "शिक्षा और छात्रवृत्ति"),
    ("business-entrepreneurship", "Business and Entrepreneurship", "व्यापार और उद्यमिता"),
    ("loans-subsidies", "Loans and Subsidies", "ऋण और सब्सिडी"),
    ("agriculture", "Agriculture", "कृषि"),
    ("women-child-welfare", "Women and Child Welfare", "महिला एवं बाल कल्याण"),
    ("employment-skill-development", "Employment and Skill Development", "रोज़गार और कौशल विकास"),
    ("senior-citizens", "Senior Citizens", "वरिष्ठ नागरिक"),
    ("disability-social-welfare", "Disability and Social Welfare", "दिव्यांग और सामाजिक कल्याण"),
    ("healthcare", "Healthcare", "स्वास्थ्य सेवा"),
    ("housing", "Housing", "आवास"),
    ("other-welfare", "Other Welfare Schemes", "अन्य कल्याण योजनाएँ"),
]


def seed(apps, schema_editor):
    Category = apps.get_model("schemes", "SchemeCategory")
    for order, (slug, en, hi) in enumerate(CATEGORIES, start=1):
        Category.objects.update_or_create(slug=slug, defaults={"name_en": en, "name_hi": hi, "sort_order": order})


class Migration(migrations.Migration):
    dependencies = [("schemes", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
