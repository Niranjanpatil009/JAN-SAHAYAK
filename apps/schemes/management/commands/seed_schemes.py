"""Loads the initial, source-checked scheme dataset (apps/schemes/seed_data.py).  Safe to run repeatedly: existing schemes are skipped."""
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.schemes import seed_data
from apps.schemes.models import (GovernmentDepartment, GovernmentScheme, OfficialSchemeSource, SchemeCategory, SchemeDocument,
                                 SchemeEligibilityRule, SchemeStatus as S)
from apps.schemes.workflow import transition


class Command(BaseCommand):
    help = "Load the initial government scheme dataset (verified ones stop at 'Verified' unless --publish is given)."

    def add_arguments(self, parser):
        parser.add_argument("--publish", action="store_true", help="Also publish the verified schemes so citizens can see them as confirmed.")
        parser.add_argument("--overwrite", action="store_true", help="Delete and recreate schemes that already exist (loses admin edits to them!).")

    def handle(self, *args, **opts):
        depts = {k: GovernmentDepartment.objects.get_or_create(name_en=v["name_en"], level=v["level"], state=v["state"], defaults=v)[0] for k, v in seed_data.DEPARTMENTS.items()}
        created = skipped = 0
        for d in seed_data.SCHEMES:
            if GovernmentScheme.objects.filter(slug=d["slug"]).exists():
                if not opts["overwrite"]:
                    skipped += 1
                    continue
                GovernmentScheme.objects.filter(slug=d["slug"]).delete()
            with transaction.atomic():
                self._create(d, depts, opts["publish"])
            created += 1
            self.stdout.write(f"  {d['target']:8} {d['slug']}")
        self.stdout.write(self.style.SUCCESS(f"Created {created} scheme(s), skipped {skipped} existing."))

    def _create(self, d, depts, publish):
        scheme = GovernmentScheme(department=depts[d["dept"]], category=SchemeCategory.objects.get(slug=d["category"]),
                                  **{k: d[k] for k in ("slug", "name_en", "name_hi", "summary_en", "summary_hi", "description_en", "level", "state", "beneficiaries_en",
                                                       "eligibility_summary_en", "benefits_en", "how_to_apply_en", "apply_url", "guidelines_url", "application_status", "verification_notes")})
        scheme.full_clean()
        scheme.save()
        sources = []
        for title, url, kind, note in d["sources"]:
            src = OfficialSchemeSource(scheme=scheme, title=title, url=url, source_type=kind, retrieved_on=seed_data.RESEARCHED_ON, note=note)
            src.full_clean(); src.save(); sources.append(src)
        for field, op, value, desc, verified, src_i, note in d["rules"]:
            rule = SchemeEligibilityRule(scheme=scheme, field=field, operator=op, value=value, description_en=desc, is_verified=verified,
                                         source=sources[src_i] if src_i is not None else None, note=note)
            rule.full_clean(); rule.save()
        for code, name, mandatory, notes in d["documents"]:
            doc = SchemeDocument(scheme=scheme, doc_code=code, name_en=name, is_mandatory=mandatory, notes_en=notes)
            doc.full_clean(); doc.save()
        transition(scheme, S.VERIFICATION_PENDING, note=f"Initial dataset researched on {seed_data.RESEARCHED_ON}", system=True)
        if d["target"] == "verified":
            transition(scheme, S.VERIFIED, note=f"Checked against the official sources listed on {seed_data.RESEARCHED_ON}", system=True)
            if publish:
                transition(scheme, S.PUBLISHED, note="Published from the initial dataset", system=True)
