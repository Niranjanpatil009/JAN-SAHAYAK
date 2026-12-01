from pathlib import Path
import polib
from django.utils import translation
from apps.core.pages import HOME_CATEGORIES, HOW_IT_WORKS, PAGES

LOCALE = Path(__file__).resolve().parent.parent / "locale" / "hi" / "LC_MESSAGES"


def test_hindi_catalog_is_complete():
    po = polib.pofile(str(LOCALE / "django.po"))
    assert not po.untranslated_entries() and not po.fuzzy_entries()


def test_compiled_catalog_is_up_to_date():
    po, mo = polib.pofile(str(LOCALE / "django.po")), polib.mofile(str(LOCALE / "django.mo"))
    assert {e.msgid: e.msgstr for e in po} == {e.msgid: e.msgstr for e in mo}


def test_every_page_title_and_card_has_hindi():
    texts = [p.title for p in PAGES] + [p.label for p in PAGES] + [c[1] for c in HOME_CATEGORIES] + list(HOW_IT_WORKS)
    with translation.override("en"):
        english = [str(t) for t in texts]
    with translation.override("hi"):
        hindi = [str(t) for t in texts]
    assert all(h != e for h, e in zip(hindi, english) if e not in ("Healthcare",))  # none left untranslated
