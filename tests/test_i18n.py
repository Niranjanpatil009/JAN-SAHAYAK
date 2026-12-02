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


def test_no_unreviewed_fuzzy_matches_in_catalog():
    """makemessages 'guesses' translations from similar strings (marked #| msgid). They are often WRONG; each must be reviewed and the marker removed."""
    po = polib.pofile(str(LOCALE / "django.po"))
    assert not [e.msgid for e in po if e.previous_msgid or "fuzzy" in e.flags]


def test_different_english_texts_never_share_one_hindi_translation():
    from collections import defaultdict
    seen, allowed = defaultdict(set), {frozenset({"Full name", "full name"}), frozenset({"Email address", "email address"}),
                                       frozenset({"Senior Citizens", "Senior citizen"}), frozenset({"Create an account", "Create account"})}
    for e in polib.pofile(str(LOCALE / "django.po")): seen[e.msgstr].add(e.msgid)
    dupes = [ids for ids in seen.values() if len(ids) > 1 and frozenset(ids) not in allowed]
    assert not dupes, dupes
