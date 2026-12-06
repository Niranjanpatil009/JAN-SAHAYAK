import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse
from apps.schemes import workflow
from apps.schemes.models import GovernmentScheme, SchemeEligibilityRule, SchemeStatus as S, SchemeVerificationHistory
from .factories import make_scheme

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "S3cure-pass!"


def staff(email, group=None, superuser=False):
    u = User.objects.create_user(email, PW, full_name=email, is_staff=True, is_superuser=superuser)
    if group: u.groups.add(Group.objects.get(name=group))
    return u


@pytest.fixture
def editor(): return staff("editor@example.com", "Scheme Editors")
@pytest.fixture
def reviewer(): return staff("reviewer@example.com", "Scheme Reviewers")


# ---------------------------------------------------------------- the workflow
def test_full_happy_path_writes_an_audit_trail(editor, reviewer):
    s = make_scheme()
    workflow.transition(s, S.VERIFICATION_PENDING, editor, "ready")
    workflow.transition(s, S.VERIFIED, reviewer, "checked")
    workflow.transition(s, S.PUBLISHED, reviewer)
    workflow.transition(s, S.CLOSED, reviewer)
    workflow.transition(s, S.ARCHIVED, reviewer)
    s.refresh_from_db()
    assert s.status == S.ARCHIVED
    trail = list(SchemeVerificationHistory.objects.filter(scheme=s).order_by("id").values_list("from_status", "to_status"))
    assert trail == [("draft", "verification_pending"), ("verification_pending", "verified"), ("verified", "published"), ("published", "closed"), ("closed", "archived")]
    assert SchemeVerificationHistory.objects.filter(scheme=s, to_status="verified").get().changed_by == reviewer


@pytest.mark.parametrize("start,target", [(S.DRAFT, S.VERIFIED), (S.DRAFT, S.PUBLISHED), (S.VERIFICATION_PENDING, S.PUBLISHED), (S.VERIFIED, S.CLOSED), (S.ARCHIVED, S.PUBLISHED), (S.CLOSED, S.PUBLISHED), (S.DRAFT, S.DRAFT)])
def test_illegal_jumps_are_refused(start, target):
    s = make_scheme(status=start)
    with pytest.raises(workflow.WorkflowError): workflow.transition(s, target, system=True)
    s.refresh_from_db(); assert s.status == start and not SchemeVerificationHistory.objects.exists()


def test_cannot_verify_an_incomplete_scheme():
    s = make_scheme(status=S.VERIFICATION_PENDING, source=False, rules=False, apply_url="", guidelines_url="", description_en="")
    with pytest.raises(workflow.WorkflowError) as e: workflow.transition(s, S.VERIFIED, system=True)
    text = " ".join(e.value.problems)
    assert "description_en is empty" in text and "official source" in text and "URL" in text


def test_cannot_verify_while_a_rule_is_unverified():
    s = make_scheme(status=S.VERIFICATION_PENDING)
    SchemeEligibilityRule.objects.create(scheme=s, field="gender", operator="eq", value="female", description_en="Women", is_verified=False)
    with pytest.raises(workflow.WorkflowError) as e: workflow.transition(s, S.VERIFIED, system=True)
    assert "not marked verified" in " ".join(e.value.problems)


def test_verifying_records_who_and_when(reviewer):
    s = make_scheme(status=S.VERIFICATION_PENDING)
    workflow.transition(s, S.VERIFIED, reviewer)
    assert s.verified_by == reviewer and s.verified_at and s.last_verified_on
    workflow.transition(s, S.VERIFICATION_PENDING, reviewer)
    assert s.verified_by is None and s.verified_at is None and s.last_verified_on is None


def test_permissions_are_enforced(editor, reviewer):
    s = make_scheme(status=S.VERIFICATION_PENDING)
    with pytest.raises(PermissionDenied): workflow.transition(s, S.VERIFIED, editor)            # editors cannot verify
    workflow.transition(s, S.VERIFIED, reviewer)
    with pytest.raises(PermissionDenied): workflow.transition(s, S.PUBLISHED, editor)           # ...or publish
    with pytest.raises(PermissionDenied): workflow.transition(s, S.PUBLISHED, None)
    citizen = User.objects.create_user("c@example.com", PW, full_name="C")
    with pytest.raises(PermissionDenied): workflow.transition(s, S.PUBLISHED, citizen)


def test_maker_checker_rule(settings, editor, reviewer):
    settings.SCHEME_MAKER_CHECKER = True
    s = make_scheme(status=S.VERIFICATION_PENDING, created_by=reviewer)
    with pytest.raises(workflow.WorkflowError) as e: workflow.transition(s, S.VERIFIED, reviewer)     # the author may not verify
    assert "Maker-checker" in str(e.value)
    other = staff("other@example.com", "Scheme Reviewers")
    workflow.transition(s, S.VERIFIED, other)
    settings.SCHEME_MAKER_CHECKER = False
    s2 = make_scheme(slug="two", status=S.VERIFICATION_PENDING, created_by=reviewer)
    workflow.transition(s2, S.VERIFIED, reviewer)                                                       # allowed when the rule is off


def test_available_transitions_depend_on_permissions(editor, reviewer):
    s = make_scheme(status=S.VERIFICATION_PENDING)
    assert S.VERIFIED not in workflow.available_transitions(s, editor) and S.VERIFIED in workflow.available_transitions(s, reviewer)


def test_failed_transition_is_atomic(reviewer, monkeypatch):
    s = make_scheme(status=S.VERIFICATION_PENDING)
    monkeypatch.setattr(SchemeVerificationHistory.objects, "create", lambda **k: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError): workflow.transition(s, S.VERIFIED, reviewer)
    assert GovernmentScheme.objects.get(pk=s.pk).status == S.VERIFICATION_PENDING                  # rolled back


# ---------------------------------------------------------------- roles / groups
def test_groups_are_created_with_the_right_permissions():
    ed, rv = Group.objects.get(name="Scheme Editors"), Group.objects.get(name="Scheme Reviewers")
    ed_perms, rv_perms = set(ed.permissions.values_list("codename", flat=True)), set(rv.permissions.values_list("codename", flat=True))
    assert {"add_governmentscheme", "change_governmentscheme", "add_schemeeligibilityrule"} <= ed_perms and not {"verify_scheme", "publish_scheme"} & ed_perms
    assert {"verify_scheme", "publish_scheme", "view_governmentscheme"} <= rv_perms and "add_governmentscheme" not in rv_perms and "delete_governmentscheme" not in rv_perms


# ---------------------------------------------------------------- Django admin: authentication & permissions
def login(user):
    c = Client(); c.force_login(user); return c


def test_admin_requires_login_and_staff_status(client):
    assert client.get("/admin/schemes/governmentscheme/").status_code == 302
    citizen = User.objects.create_user("c@example.com", PW, full_name="C")
    assert login(citizen).get("/admin/schemes/governmentscheme/").status_code == 302           # citizen: not staff


def test_staff_without_scheme_permissions_cannot_see_schemes():
    nobody = staff("nobody@example.com")
    assert login(nobody).get("/admin/schemes/governmentscheme/").status_code == 403


def test_editor_and_reviewer_see_the_scheme_list(editor, reviewer):
    make_scheme()
    assert login(editor).get("/admin/schemes/governmentscheme/").status_code == 200
    assert login(reviewer).get("/admin/schemes/governmentscheme/").status_code == 200


def test_editor_can_create_a_scheme_through_the_admin_and_it_starts_as_draft(editor):
    s0 = make_scheme(slug="seed")                          # only to create department/category rows
    c = login(editor)
    data = {"name_en": "New Scheme", "slug": "new-scheme", "summary_en": "s", "level": "central", "department": s0.department_id, "category": s0.category_id,
            "description_en": "d", "beneficiaries_en": "b", "eligibility_summary_en": "e", "benefits_en": "x", "application_status": "unknown",
            **{f"{p}-TOTAL_FORMS": "0" for p in ("sources", "rules", "documents", "updates", "history")}, **{f"{p}-INITIAL_FORMS": "0" for p in ("sources", "rules", "documents", "updates", "history")}}
    r = c.post("/admin/schemes/governmentscheme/add/", data)
    assert r.status_code == 302, getattr(r, "context", None) and r.context["adminform"].form.errors
    s = GovernmentScheme.objects.get(slug="new-scheme")
    assert s.status == S.DRAFT and s.created_by == editor and s.last_edited_by == editor


def test_status_cannot_be_forged_through_the_edit_form(editor):
    s = make_scheme()
    r = login(editor).get(f"/admin/schemes/governmentscheme/{s.pk}/change/")
    assert r.status_code == 200 and "status" not in r.context["adminform"].form.fields           # read-only: only the workflow can change it


def test_editor_cannot_run_verify_or_publish_actions_reviewer_can(editor, reviewer):
    s = make_scheme(status=S.VERIFICATION_PENDING)
    url = "/admin/schemes/governmentscheme/"
    page = login(editor).get(url).content.decode()
    assert "mark_verified" not in page and "submit_for_verification" in page                    # action hidden from editors
    r = login(editor).post(url, {"action": "mark_verified", "_selected_action": [s.pk]}, follow=True)
    s.refresh_from_db(); assert s.status == S.VERIFICATION_PENDING                              # and a forged POST does nothing
    r = login(reviewer).post(url, {"action": "mark_verified", "_selected_action": [s.pk]}, follow=True)
    s.refresh_from_db(); assert s.status == S.VERIFIED
    r = login(reviewer).post(url, {"action": "publish", "_selected_action": [s.pk]}, follow=True)
    s.refresh_from_db(); assert s.status == S.PUBLISHED


def test_admin_action_reports_checklist_problems_instead_of_verifying(reviewer):
    s = make_scheme(status=S.VERIFICATION_PENDING, source=False)
    r = login(reviewer).post("/admin/schemes/governmentscheme/", {"action": "mark_verified", "_selected_action": [s.pk]}, follow=True)
    s.refresh_from_db()
    assert s.status == S.VERIFICATION_PENDING and "official source" in r.content.decode()


def test_editing_a_published_scheme_sends_it_back_to_pending(reviewer, editor):
    s = make_scheme(status=S.PUBLISHED)
    c = login(reviewer)
    r = c.get(f"/admin/schemes/governmentscheme/{s.pk}/change/")
    assert r.status_code == 200
    # exercise the real code path through the admin view instead of fakes
    data = {k: getattr(s, k) for k in ("name_en", "slug", "summary_en", "description_en", "beneficiaries_en", "eligibility_summary_en", "benefits_en", "level", "state", "apply_url", "application_status")}
    data.update(department=s.department_id, category=s.category_id, benefits_en="CHANGED benefit")
    for p, n in (("sources", s.sources.count()), ("rules", s.rules.count()), ("documents", 0), ("updates", 0), ("history", s.history.count())):
        data[f"{p}-TOTAL_FORMS"], data[f"{p}-INITIAL_FORMS"] = str(n), str(n)
    for i, src in enumerate(s.sources.all()): data.update({f"sources-{i}-id": src.pk, f"sources-{i}-scheme": s.pk, f"sources-{i}-title": src.title, f"sources-{i}-url": src.url, f"sources-{i}-source_type": src.source_type, f"sources-{i}-retrieved_on": src.retrieved_on.isoformat(), f"sources-{i}-note": src.note})
    for i, ru in enumerate(s.rules.all()): data.update({f"rules-{i}-id": ru.pk, f"rules-{i}-scheme": s.pk, f"rules-{i}-field": ru.field, f"rules-{i}-operator": ru.operator, f"rules-{i}-value": "18", f"rules-{i}-description_en": ru.description_en, f"rules-{i}-is_mandatory": "on", f"rules-{i}-is_verified": "on"})
    r = c.post(f"/admin/schemes/governmentscheme/{s.pk}/change/", data)
    assert r.status_code == 302, r.context["adminform"].form.errors if r.context else r.content[:300]
    s.refresh_from_db()
    assert s.status == S.VERIFICATION_PENDING and s.benefits_en == "CHANGED benefit"
    assert SchemeVerificationHistory.objects.filter(scheme=s, to_status="verification_pending", note__contains="edited after verification").exists()


def test_only_superusers_may_delete_schemes(reviewer):
    s = make_scheme()
    assert login(reviewer).post(f"/admin/schemes/governmentscheme/{s.pk}/delete/", {"post": "yes"}).status_code == 403
    root = staff("root@example.com", superuser=True)
    assert login(root).post(f"/admin/schemes/governmentscheme/{s.pk}/delete/", {"post": "yes"}).status_code == 302


def test_history_is_read_only_in_admin(reviewer):
    s = make_scheme(); workflow.transition(s, S.VERIFICATION_PENDING, system=True)
    c = login(staff("root@example.com", superuser=True))
    assert c.get("/admin/schemes/schemeverificationhistory/").status_code == 200 and c.get("/admin/schemes/schemeverificationhistory/add/").status_code == 403
