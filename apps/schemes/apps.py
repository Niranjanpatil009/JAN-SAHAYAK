from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_scheme_groups(sender, **kwargs):
    """Creates the two staff roles after every migrate (idempotent). Editors write content; Reviewers verify and publish it."""
    from django.contrib.auth.models import Group, Permission
    def perms(*codenames):
        return list(Permission.objects.filter(content_type__app_label="schemes", codename__in=codenames))
    models = ["governmentscheme", "schemeeligibilityrule", "schemedocument", "officialschemesource", "schemeupdate", "governmentdepartment"]
    editor = Group.objects.get_or_create(name="Scheme Editors")[0]
    editor.permissions.set(perms(*[f"{a}_{m}" for m in models for a in ("add", "change", "view")], "view_schemecategory", "view_schemeverificationhistory"))
    reviewer = Group.objects.get_or_create(name="Scheme Reviewers")[0]
    reviewer.permissions.set(perms(*[f"view_{m}" for m in models], "change_governmentscheme", "verify_scheme", "publish_scheme", "view_schemecategory", "view_schemeverificationhistory"))


class SchemesConfig(AppConfig):
    name = "apps.schemes"

    def ready(self):
        post_migrate.connect(create_scheme_groups, sender=self)
