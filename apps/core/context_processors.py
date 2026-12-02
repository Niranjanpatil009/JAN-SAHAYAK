from .pages import OFFICIAL_SOURCES, PAGES


def site(request):
    """Makes navigation data available to every template (see TEMPLATES in settings)."""
    by_slug = {p.slug: p for p in PAGES}
    return {
        "nav_main": [p for p in PAGES if p.group == "main"], "nav_categories": [p for p in PAGES if p.group == "category"],
        "nav_login": by_slug["login"], "nav_about": by_slug["about"],
        "footer_pages": [by_slug[s] for s in ("dashboard", "privacy", "contact", "about")],
        "official_sources": OFFICIAL_SOURCES,
    }
