from django.urls import reverse
from rest_framework import serializers
from .models import (CONFIRMED_STATUSES, GovernmentScheme, OfficialSchemeSource, SchemeCategory, SchemeDocument, SchemeEligibilityRule, SchemeStatus, SchemeUpdate)


class CategorySerializer(serializers.ModelSerializer):
    name = serializers.CharField(read_only=True)

    class Meta:
        model = SchemeCategory
        fields = ("slug", "name", "name_en", "name_hi")


class RuleSerializer(serializers.ModelSerializer):
    description = serializers.CharField(read_only=True)

    class Meta:
        model = SchemeEligibilityRule
        fields = ("field", "operator", "value", "or_group", "description", "is_mandatory", "is_verified")


class DocumentSerializer(serializers.ModelSerializer):
    name = serializers.CharField(read_only=True)

    class Meta:
        model = SchemeDocument
        fields = ("doc_code", "name", "is_mandatory")


class SourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfficialSchemeSource
        fields = ("title", "url", "source_type", "retrieved_on", "note")


class UpdateSerializer(serializers.ModelSerializer):
    title = serializers.CharField(read_only=True)
    body = serializers.CharField(read_only=True)

    class Meta:
        model = SchemeUpdate
        fields = ("update_type", "title", "body", "published_on")


class SchemeListSerializer(serializers.ModelSerializer):
    name = serializers.CharField(read_only=True)
    summary = serializers.CharField(read_only=True)
    category = CategorySerializer(read_only=True)
    department = serializers.SerializerMethodField()
    is_verified = serializers.SerializerMethodField()
    notice = serializers.SerializerMethodField()
    web_url = serializers.SerializerMethodField()

    class Meta:
        model = GovernmentScheme
        fields = ("slug", "name", "name_en", "name_hi", "summary", "level", "state", "category", "department", "status", "is_verified", "notice",
                  "application_status", "deadline", "last_verified_on", "apply_url", "web_url")

    def get_department(self, obj): return obj.department.name
    def get_is_verified(self, obj): return obj.status in CONFIRMED_STATUSES
    def get_notice(self, obj):
        return "Verification Pending: this information has not been confirmed against official sources." if obj.status == SchemeStatus.VERIFICATION_PENDING else ""
    def get_web_url(self, obj):
        request = self.context.get("request")
        path = reverse("scheme_detail", args=[obj.slug])
        return request.build_absolute_uri(path) if request else path


class SchemeDetailSerializer(SchemeListSerializer):
    description = serializers.CharField(read_only=True)
    beneficiaries = serializers.CharField(read_only=True)
    eligibility_summary = serializers.CharField(read_only=True)
    benefits = serializers.CharField(read_only=True)
    how_to_apply = serializers.CharField(read_only=True)
    rules = RuleSerializer(many=True, read_only=True)
    documents = DocumentSerializer(many=True, read_only=True)
    sources = SourceSerializer(many=True, read_only=True)
    updates = serializers.SerializerMethodField()

    class Meta(SchemeListSerializer.Meta):
        fields = SchemeListSerializer.Meta.fields + ("description", "beneficiaries", "eligibility_summary", "benefits", "how_to_apply", "guidelines_url", "rules", "documents", "sources", "updates")

    def get_updates(self, obj):
        return UpdateSerializer(obj.updates.filter(is_visible=True)[:5], many=True).data
