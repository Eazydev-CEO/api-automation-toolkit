"""Forms for webhook provider management."""
from django import forms

from apps.webhooks.models import WebhookProvider


class WebhookProviderForm(forms.ModelForm):
    class Meta:
        model = WebhookProvider
        fields = ["name", "secret_key", "signature_header", "algorithm", "is_active", "notes"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Stripe payments"}),
            "secret_key": forms.TextInput(attrs={"class": "form-control", "placeholder": "whsec_…"}),
            "signature_header": forms.TextInput(attrs={"class": "form-control", "placeholder": "X-Signature"}),
            "algorithm": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
