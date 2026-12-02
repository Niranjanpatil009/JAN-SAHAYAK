"""One ModelForm per wizard step, generated from spec.py. The server is the final authority: JavaScript only improves usability."""
from functools import lru_cache
from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from . import spec
from .models import CitizenProfile

EMPTY = {"select": "", "text": "", "checks": [], "number": None, "decimal": None, "date": None}


class StepForm(forms.ModelForm):
    step = 0

    def __init__(self, *args, user=None, **kw):
        super().__init__(*args, **kw)
        self.user = user
        for sf in spec.fields_for_step(self.step):
            field = self.fields[sf.key]
            field.required = False                         # required-ness is applied in clean() because it is CONDITIONAL
            field.label, field.help_text = sf.label, sf.help
            w = field.widget
            if sf.kind == "select":
                field.choices = [("", _("Select…"))] + list(sf.options)
                w.attrs["class"] = "form-select"
            elif sf.kind == "checks":
                w.attrs["class"] = "form-check-input"
            else:
                w.attrs["class"] = "form-control"
            if sf.kind in ("number", "decimal"):
                w.attrs.update(min=sf.min, max=sf.max, inputmode="decimal" if sf.kind == "decimal" else "numeric", step="0.01" if sf.kind == "decimal" else "1")
            if sf.kind == "date":
                field.widget = forms.DateInput(format="%Y-%m-%d", attrs={"type": "date", "class": "form-control", "min": "1900-01-01", "max": timezone.localdate().isoformat(), "autocomplete": "bday"})
            if sf.key == "pincode": w.attrs.update(inputmode="numeric", maxlength=6, pattern="[1-9][0-9]{5}")
            if sf.required: w.attrs["aria-required"] = "true"
            if sf.key == "district": w.attrs["autocomplete"] = "off"

    # -- values used to decide which conditional fields are visible
    def _values(self):
        v = self.instance.as_values() if self.instance.pk else {}
        if self.is_bound:
            for sf in spec.fields_for_step(self.step):
                v[sf.key] = self.data.getlist(sf.key) if sf.kind == "checks" else self.data.get(sf.key, "")
        return v

    def clean(self):
        data = super().clean()
        values = {**self._values(), **data}
        for sf in spec.fields_for_step(self.step):
            if sf.storage != "model" and sf.key not in self.fields: continue
            if not spec.visible(sf, values):
                data[sf.key] = EMPTY[sf.kind]                   # hidden answers are discarded, never kept stale
                values[sf.key] = data[sf.key]
            elif sf.required and spec.is_empty(data.get(sf.key)) and sf.key not in self.errors:
                self.add_error(sf.key, self.fields[sf.key].error_messages["required"])
        self._cross_checks(data)
        return data

    def _cross_checks(self, d):
        err = self.add_error
        if "district" in d and d.get("state") == "Maharashtra" and d["district"] and d["district"] not in spec.MH_VALUES and "district" not in self.errors:
            err("district", _("Please choose a district from the list for Maharashtra."))
        if "dependents" in d and d.get("family_members") is not None and d.get("dependents") is not None and d["dependents"] > d["family_members"] - 1:
            err("dependents", _("Dependents cannot be more than the other family members."))
        if "score_type" in d:
            t, v = d.get("score_type"), d.get("score_value")
            if v is not None and not t: err("score_type", _("Choose percentage or CGPA."))
            elif t and v is None: err("score_value", _("Enter your result."))
            elif t == "cgpa" and v is not None and v > 10: err("score_value", _("CGPA cannot be more than 10."))

    # -- template helper: one row per field with its visibility rule
    def rows(self):
        values, out = self._values(), []
        for sf in spec.fields_for_step(self.step):
            bf = self[sf.key]
            if bf.errors:
                bf.field.widget.attrs["class"] = bf.field.widget.attrs.get("class", "") + " is-invalid"
                bf.field.widget.attrs["aria-invalid"] = "true"
            import json
            out.append({"bf": bf, "spec": sf, "hidden": not spec.visible(sf, values), "rule": json.dumps(sf.show) if sf.show else ""})
        return out

    def save(self, commit=True):
        obj = super().save(commit=commit)
        if self.step == 0 and "full_name" in self.cleaned_data and self.user:
            self.user.full_name = self.cleaned_data["full_name"]
            self.user.save(update_fields=["full_name"])
        return obj


@lru_cache(maxsize=None)
def step_form_class(step):
    keys = [f.key for f in spec.fields_for_step(step) if f.storage == "model"]
    attrs = {"step": step}
    for sf in spec.fields_for_step(step):
        if sf.kind == "checks":
            attrs[sf.key] = forms.MultipleChoiceField(choices=sf.options, required=False, widget=forms.CheckboxSelectMultiple)
        if sf.storage == "user":
            attrs[sf.key] = forms.CharField(max_length=sf.max_length, required=False)
    attrs["Meta"] = type("Meta", (), {"model": CitizenProfile, "fields": keys})
    return type(f"ProfileStep{step + 1}Form", (StepForm,), attrs)
