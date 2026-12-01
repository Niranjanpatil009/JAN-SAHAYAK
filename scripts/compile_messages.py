"""Compile locale/*/LC_MESSAGES/django.po -> django.mo WITHOUT needing GNU gettext (handy on Windows).
Usage:  python scripts/compile_messages.py
If you have gettext installed you can use the standard `python manage.py compilemessages` instead."""
from pathlib import Path
import polib

for po_path in sorted(Path(__file__).resolve().parent.parent.joinpath("locale").glob("*/LC_MESSAGES/django.po")):
    po = polib.pofile(str(po_path))
    po.save_as_mofile(str(po_path.with_suffix(".mo")))
    print(f"{po_path.parent.parent.name}: {len(po.translated_entries())}/{len(po)} translated -> {po_path.with_suffix('.mo').name}")
