"""Form used to simulate dispatching an event (demonstrates idempotency)."""
import json

from django import forms


class DispatchForm(forms.Form):
    idempotency_key = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "order-1042-paid"}),
        help_text="Send the same key twice — the second call is skipped.",
    )
    source_system = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "payments"}),
    )
    event_type = forms.CharField(
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "charge.succeeded"}),
    )
    payload = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control code", "rows": 5, "spellcheck": "false"}),
        help_text="Optional JSON payload.",
    )

    def clean_payload(self):
        raw = (self.cleaned_data.get("payload") or "").strip()
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise forms.ValidationError(f"Invalid JSON: {exc}") from exc
